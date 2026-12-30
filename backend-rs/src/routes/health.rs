use axum::extract::State;
use axum::http::StatusCode;
use axum::Json;
use serde::Serialize;

use crate::state::AppState;

#[derive(Serialize)]
pub struct HealthResponse {
    pub status: &'static str,
    pub app: String,
    pub service: &'static str,
}

#[derive(Serialize)]
pub struct ReadyResponse {
    pub status: &'static str,
    pub service: &'static str,
    pub postgres: &'static str,
    pub python_worker: &'static str,
    pub jwt_local_verify: bool,
}

pub async fn health(State(state): State<AppState>) -> Json<HealthResponse> {
    Json(HealthResponse {
        status: "ok",
        app: state.config.app_name.clone(),
        service: "rust-core",
    })
}

pub async fn ready(State(state): State<AppState>) -> (StatusCode, Json<ReadyResponse>) {
    let postgres_status = match &state.db {
        Some(pool) => match sqlx::query_scalar::<_, i32>("SELECT 1").fetch_one(pool).await {
            Ok(_) => "ok",
            Err(_) => "error",
        },
        None => "not_configured",
    };

    let worker_health_url = format!(
        "{}{}/health",
        state.config.python_worker_url, state.config.api_prefix
    );
    let worker_status = match state.http_client.get(&worker_health_url).send().await {
        Ok(resp) if resp.status().is_success() => "ok",
        _ => "unreachable",
    };

    let is_ready = worker_status == "ok" && postgres_status != "error";
    let status_code = if is_ready {
        StatusCode::OK
    } else {
        StatusCode::SERVICE_UNAVAILABLE
    };

    (
        status_code,
        Json(ReadyResponse {
            status: if is_ready { "ready" } else { "degraded" },
            service: "rust-core",
            postgres: postgres_status,
            python_worker: worker_status,
            jwt_local_verify: state.config.jwt_secret_configured(),
        }),
    )
}
