use std::sync::Arc;
use std::time::Duration;

use reqwest::Client;
use sqlx::postgres::PgPoolOptions;
use sqlx::PgPool;
use tracing::{info, warn};

use crate::config::Config;

#[derive(Clone)]
pub struct AppState {
    pub config: Arc<Config>,
    pub http_client: Client,
    pub db: Option<PgPool>,
}

impl AppState {
    pub async fn init(config: Config) -> Self {
        let http_client = Client::builder()
            .pool_max_idle_per_host(64)
            .connect_timeout(Duration::from_secs(10))
            .timeout(Duration::from_secs(180))
            .danger_accept_invalid_certs(!config.verify_ssl)
            .build()
            .expect("failed to build reqwest client");

        let db = match &config.database_url {
            Some(url) => match PgPoolOptions::new()
                .max_connections(20)
                .acquire_timeout(Duration::from_secs(5))
                .connect(url)
                .await
            {
                Ok(pool) => {
                    info!("Connected to Postgres pool via DATABASE_URL");
                    Some(pool)
                }
                Err(err) => {
                    warn!(error = %err, "Failed to connect DATABASE_URL at startup; running in proxy-only mode");
                    None
                }
            },
            None => {
                info!("DATABASE_URL not set; running Phase 0 Strangler Gateway mode");
                None
            }
        };

        Self {
            config: Arc::new(config),
            http_client,
            db,
        }
    }
}
