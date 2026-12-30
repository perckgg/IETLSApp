mod config;
mod error;
mod proxy;
mod routes;
mod state;

use std::net::SocketAddr;

use axum::http::{HeaderName, HeaderValue, Method};
use axum::routing::{any, get};
use axum::Router;
use tokio::net::TcpListener;
use tower_http::compression::CompressionLayer;
use tower_http::cors::{AllowOrigin, CorsLayer};
use tower_http::trace::TraceLayer;
use tracing::info;
use tracing_subscriber::EnvFilter;

use crate::config::Config;
use crate::state::AppState;

fn build_cors_layer(origins: &[String]) -> CorsLayer {
    let has_wildcard = origins.iter().any(|o| o == "*");
    let parsed: Vec<HeaderValue> = origins
        .iter()
        .filter(|o| o.as_str() != "*")
        .filter_map(|origin| HeaderValue::from_str(origin).ok())
        .collect();

    let allow_origin = if has_wildcard || parsed.is_empty() {
        AllowOrigin::mirror_request()
    } else {
        AllowOrigin::list(parsed)
    };

    CorsLayer::new()
        .allow_origin(allow_origin)
        .allow_credentials(true)
        .allow_methods([
            Method::GET,
            Method::POST,
            Method::PUT,
            Method::PATCH,
            Method::DELETE,
            Method::OPTIONS,
        ])
        .allow_headers([
            HeaderName::from_static("authorization"),
            HeaderName::from_static("content-type"),
            HeaderName::from_static("accept"),
            HeaderName::from_static("origin"),
            HeaderName::from_static("x-requested-with"),
        ])
}

fn build_router(state: AppState) -> Router {
    let health_path = format!("{}/health", state.config.api_prefix);
    let ready_path = format!("{}/ready", state.config.api_prefix);
    let cors = build_cors_layer(&state.config.backend_cors_origins);

    Router::new()
        .route(&health_path, get(routes::health::health))
        .route(&ready_path, get(routes::health::ready))
        .fallback(any(proxy::proxy_to_python))
        .layer(CompressionLayer::new())
        .layer(TraceLayer::new_for_http())
        .layer(cors)
        .with_state(state)
}

#[tokio::main]
async fn main() {
    let env_filter = EnvFilter::try_from_default_env()
        .unwrap_or_else(|_| EnvFilter::new("ielts_backend_rs=info,tower_http=info"));

    tracing_subscriber::fmt()
        .with_env_filter(env_filter)
        .json()
        .init();

    let config = Config::from_env();
    let bind_addr: SocketAddr = config
        .bind_addr()
        .parse()
        .expect("invalid RUST_BIND_HOST:RUST_BIND_PORT");

    info!(
        app = %config.app_name,
        env = %config.app_env,
        bind = %bind_addr,
        python_worker = %config.python_worker_url,
        "Starting IELTSApp Rust Core API (Strangler Gateway)"
    );

    let state = AppState::init(config).await;
    let app = build_router(state);

    let listener = TcpListener::bind(bind_addr)
        .await
        .expect("failed to bind TCP listener");

    axum::serve(listener, app)
        .with_graceful_shutdown(shutdown_signal())
        .await
        .expect("server exited with error");
}

async fn shutdown_signal() {
    let ctrl_c = async {
        let _ = tokio::signal::ctrl_c().await;
    };

    #[cfg(unix)]
    let terminate = async {
        use tokio::signal::unix::{signal, SignalKind};
        if let Ok(mut sig) = signal(SignalKind::terminate()) {
            sig.recv().await;
        }
    };

    #[cfg(not(unix))]
    let terminate = std::future::pending::<()>();

    tokio::select! {
        _ = ctrl_c => {},
        _ = terminate => {},
    }
    info!("Shutdown signal received, draining connections...");
}

#[cfg(test)]
mod tests {
    use super::*;
    use axum::http::StatusCode;
    use axum::Json;
    use serde_json::json;

    async fn start_mock_python() -> String {
        let mock_app = Router::new()
            .route(
                "/api/health",
                get(|| async { Json(json!({"status": "ok", "app": "mock-py"})) }),
            )
            .route(
                "/api/articles/voices",
                get(|| async {
                    (
                        [("access-control-allow-origin", "http://duplicate-origin")],
                        Json(json!([{"id": "en-US-AriaNeural"}])),
                    )
                }),
            );

        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let addr = listener.local_addr().unwrap();
        tokio::spawn(async move {
            axum::serve(listener, mock_app).await.unwrap();
        });
        format!("http://{}", addr)
    }

    #[tokio::test]
    async fn health_ready_and_proxy_strip_duplicate_cors() {
        let mock_py_url = start_mock_python().await;

        let config = Config {
            app_env: "test".to_string(),
            app_name: "ielts-reading-coach".to_string(),
            api_prefix: "/api".to_string(),
            bind_host: "127.0.0.1".to_string(),
            bind_port: 0,
            backend_cors_origins: vec!["http://localhost:3000".to_string()],
            python_worker_url: mock_py_url,
            internal_worker_token: "test-token".to_string(),
            database_url: None,
            supabase_url: String::new(),
            supabase_jwt_secret: String::new(),
            verify_ssl: true,
        };

        let state = AppState::init(config).await;
        let app = build_router(state);

        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let gateway_addr = listener.local_addr().unwrap();
        tokio::spawn(async move {
            axum::serve(listener, app).await.unwrap();
        });

        let client = reqwest::Client::new();

        // 1. /api/health served directly by Rust
        let health_resp = client
            .get(format!("http://{}/api/health", gateway_addr))
            .send()
            .await
            .unwrap();
        assert_eq!(health_resp.status(), StatusCode::OK);
        let health_json: serde_json::Value = health_resp.json().await.unwrap();
        assert_eq!(health_json["status"], "ok");
        assert_eq!(health_json["service"], "rust-core");

        // 2. /api/ready checks mock python upstream
        let ready_resp = client
            .get(format!("http://{}/api/ready", gateway_addr))
            .send()
            .await
            .unwrap();
        assert_eq!(ready_resp.status(), StatusCode::OK);
        let ready_json: serde_json::Value = ready_resp.json().await.unwrap();
        assert_eq!(ready_json["python_worker"], "ok");

        // 3. Unmigrated route proxies to Python and strips duplicate CORS header
        let proxy_resp = client
            .get(format!("http://{}/api/articles/voices", gateway_addr))
            .header("origin", "http://localhost:3000")
            .send()
            .await
            .unwrap();
        assert_eq!(proxy_resp.status(), StatusCode::OK);
        assert_eq!(
            proxy_resp.headers().get("x-served-by").unwrap(),
            "python-proxy"
        );
        let cors_values: Vec<&str> = proxy_resp
            .headers()
            .get_all("access-control-allow-origin")
            .iter()
            .filter_map(|v| v.to_str().ok())
            .collect();
        assert_eq!(cors_values, vec!["http://localhost:3000"]);
        let voices_json: serde_json::Value = proxy_resp.json().await.unwrap();
        assert_eq!(voices_json[0]["id"], "en-US-AriaNeural");
    }
}
