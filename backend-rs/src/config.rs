use std::env;

#[derive(Debug, Clone)]
pub struct Config {
    pub app_env: String,
    pub app_name: String,
    pub api_prefix: String,
    pub bind_host: String,
    pub bind_port: u16,
    pub backend_cors_origins: Vec<String>,
    pub python_worker_url: String,
    pub internal_worker_token: String,
    pub database_url: Option<String>,
    pub supabase_url: String,
    pub supabase_jwt_secret: String,
    pub verify_ssl: bool,
}

impl Config {
    pub fn from_env() -> Self {
        let _ = dotenvy::dotenv();

        let app_env = env_or("APP_ENV", "development");
        let app_name = env_or("APP_NAME", "ielts-reading-coach");
        let mut api_prefix = env_or("API_PREFIX", "/api");
        if !api_prefix.starts_with('/') {
            api_prefix.insert(0, '/');
        }
        api_prefix = api_prefix.trim_end_matches('/').to_string();

        let bind_host = env_or("RUST_BIND_HOST", "0.0.0.0");
        let bind_port = env::var("RUST_BIND_PORT")
            .ok()
            .and_then(|v| v.parse::<u16>().ok())
            .unwrap_or(8000);

        let raw_cors = env_or(
            "BACKEND_CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000",
        );
        let backend_cors_origins = parse_cors_origins(&raw_cors);

        let python_worker_url = env_or("PYTHON_WORKER_URL", "http://127.0.0.1:8001")
            .trim_end_matches('/')
            .to_string();
        let internal_worker_token = env_or("INTERNAL_WORKER_TOKEN", "");

        let database_url = env::var("DATABASE_URL")
            .ok()
            .map(|v| v.trim().to_string())
            .filter(|v| !v.is_empty() && !v.contains("your-password"));

        let supabase_url = env_or("SUPABASE_URL", "");
        let supabase_jwt_secret = env_or("SUPABASE_JWT_SECRET", "");
        let verify_ssl = !matches!(
            env_or("VERIFY_SSL", "true").to_lowercase().as_str(),
            "false" | "0" | "no"
        );

        Self {
            app_env,
            app_name,
            api_prefix,
            bind_host,
            bind_port,
            backend_cors_origins,
            python_worker_url,
            internal_worker_token,
            database_url,
            supabase_url,
            supabase_jwt_secret,
            verify_ssl,
        }
    }

    pub fn bind_addr(&self) -> String {
        format!("{}:{}", self.bind_host, self.bind_port)
    }

    pub fn jwt_secret_configured(&self) -> bool {
        !self.supabase_jwt_secret.is_empty()
            && !self.supabase_jwt_secret.contains("your-jwt-secret")
    }
}

fn env_or(key: &str, default: &str) -> String {
    env::var(key)
        .ok()
        .map(|v| v.trim().to_string())
        .filter(|v| !v.is_empty())
        .unwrap_or_else(|| default.to_string())
}

pub fn parse_cors_origins(raw: &str) -> Vec<String> {
    let trimmed = raw.trim();
    if trimmed.starts_with('[') {
        if let Ok(parsed) = serde_json::from_str::<Vec<String>>(trimmed) {
            return parsed
                .into_iter()
                .map(|s| s.trim().to_string())
                .filter(|s| !s.is_empty())
                .collect();
        }
    }
    trimmed
        .split(',')
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .collect()
}

#[cfg(test)]
mod tests {
    use super::parse_cors_origins;

    #[test]
    fn parses_json_array_cors() {
        let origins = parse_cors_origins(r#"["http://localhost:3000","http://127.0.0.1:3000"]"#);
        assert_eq!(
            origins,
            vec!["http://localhost:3000", "http://127.0.0.1:3000"]
        );
    }

    #[test]
    fn parses_csv_cors() {
        let origins = parse_cors_origins("http://localhost:3000, http://127.0.0.1:8501 ");
        assert_eq!(
            origins,
            vec!["http://localhost:3000", "http://127.0.0.1:8501"]
        );
    }
}
