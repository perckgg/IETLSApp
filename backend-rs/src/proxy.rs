use axum::body::Body;
use axum::extract::{Request, State};
use axum::http::{HeaderName, HeaderValue, Response, StatusCode};
use tracing::{debug, error};

use crate::error::AppError;
use crate::state::AppState;

/// Strip hop-by-hop headers that must not be forwarded between proxy hops.
fn is_hop_by_hop(name: &str) -> bool {
    matches!(
        name,
        "connection"
            | "keep-alive"
            | "proxy-authenticate"
            | "proxy-authorization"
            | "te"
            | "trailers"
            | "transfer-encoding"
            | "upgrade"
            | "host"
    )
}

/// Strip CORS headers from upstream Python responses so Rust's CorsLayer is
/// the single authoritative CORS source (prevents duplicate Access-Control-* headers).
fn is_upstream_cors_header(name: &str) -> bool {
    name.starts_with("access-control-")
}

pub async fn proxy_to_python(
    State(state): State<AppState>,
    req: Request,
) -> Result<Response<Body>, AppError> {
    let method = req.method().clone();
    let path_and_query = req
        .uri()
        .path_and_query()
        .map(|pq| pq.as_str())
        .unwrap_or("/");

    let target_url = format!("{}{}", state.config.python_worker_url, path_and_query);
    debug!(%method, %target_url, "Proxying request to Python backend");

    let has_request_body = !matches!(
        method,
        axum::http::Method::GET | axum::http::Method::HEAD | axum::http::Method::OPTIONS
    );
    let mut upstream_req = state.http_client.request(method, &target_url);

    for (name, value) in req.headers() {
        let lower = name.as_str().to_ascii_lowercase();
        if is_hop_by_hop(&lower) {
            continue;
        }
        upstream_req = upstream_req.header(name, value);
    }

    if !state.config.internal_worker_token.is_empty() {
        upstream_req = upstream_req.header(
            "x-internal-token",
            state.config.internal_worker_token.as_str(),
        );
    }

    // Stream request body without buffering in memory (supports large PDF uploads).
    if has_request_body {
        let body_stream = req.into_body().into_data_stream();
        upstream_req = upstream_req.body(reqwest::Body::wrap_stream(body_stream));
    }

    let upstream_resp = upstream_req.send().await.map_err(|err| {
        error!(error = %err, %target_url, "Upstream Python request failed");
        AppError::bad_gateway(format!("Upstream Python service unavailable: {err}"))
    })?;

    let status = StatusCode::from_u16(upstream_resp.status().as_u16())
        .unwrap_or(StatusCode::BAD_GATEWAY);

    let mut response_builder = Response::builder().status(status);
    if let Some(headers_mut) = response_builder.headers_mut() {
        for (name, value) in upstream_resp.headers() {
            let lower = name.as_str().to_ascii_lowercase();
            if is_hop_by_hop(&lower) || is_upstream_cors_header(&lower) {
                continue;
            }
            if let (Ok(hn), Ok(hv)) = (
                HeaderName::from_bytes(name.as_str().as_bytes()),
                HeaderValue::from_bytes(value.as_bytes()),
            ) {
                headers_mut.append(hn, hv);
            }
        }
        headers_mut.insert(
            HeaderName::from_static("x-served-by"),
            HeaderValue::from_static("python-proxy"),
        );
    }

    // Stream response body (supports audio/mpeg streaming and PDF downloads).
    let stream = upstream_resp.bytes_stream();
    response_builder
        .body(Body::from_stream(stream))
        .map_err(|err| AppError::internal(format!("Failed to construct proxy response: {err}")))
}
