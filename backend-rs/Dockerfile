# syntax=docker/dockerfile:1
# ───────────────────────────────────────────────────────
#  IELTSApp Rust Core API – multi-stage Docker build
# ───────────────────────────────────────────────────────
#  Rust 1.85 slim · Axum + Tokio + sqlx (rustls)
#
#  Behind corporate SSL inspection (e.g. Zscaler), pass your public root CA:
#    docker build --secret id=extra_ca,src=/path/to/corp-root.crt ./backend-rs
# ───────────────────────────────────────────────────────

# ── Stage 1: builder ──────────────────────────────────
FROM rust:1.85-slim-bookworm AS builder

# Optionally trust a corporate public Root CA during build (no-op if omitted)
RUN --mount=type=secret,id=extra_ca \
    if [ -s /run/secrets/extra_ca ]; then \
      awk '/BEGIN CERTIFICATE/{n++} n{print > ("/usr/local/share/ca-certificates/extra-ca-" n ".crt")}' /run/secrets/extra_ca && \
      update-ca-certificates; \
    fi

WORKDIR /build

# Cache dependency compilation by building a dummy main first
COPY Cargo.toml Cargo.lock* ./
RUN mkdir -p src && \
    echo "fn main() {}" > src/main.rs && \
    cargo build --release && \
    rm -rf src

# Copy actual source and build release binary
COPY src ./src
RUN touch src/main.rs && cargo build --release

# ── Stage 2: runtime ─────────────────────────────────
FROM debian:bookworm-slim AS runtime

LABEL maintainer="IELTSApp Team"
LABEL description="IELTS Reading Coach – Rust Core API & Strangler Gateway"

RUN apt-get update && \
    apt-get install -y --no-install-recommends ca-certificates curl && \
    rm -rf /var/lib/apt/lists/* && \
    groupadd --gid 1000 appuser && \
    useradd --uid 1000 --gid appuser --create-home appuser

# Optionally trust corporate public Root CA in dev runtime images (no-op if omitted)
RUN --mount=type=secret,id=extra_ca \
    if [ -s /run/secrets/extra_ca ]; then \
      awk '/BEGIN CERTIFICATE/{n++} n{print > ("/usr/local/share/ca-certificates/extra-ca-" n ".crt")}' /run/secrets/extra_ca && \
      update-ca-certificates; \
    fi

WORKDIR /app

COPY --from=builder /build/target/release/ielts-backend-rs /usr/local/bin/ielts-backend-rs

ENV APP_ENV=production \
    APP_NAME=ielts-reading-coach \
    API_PREFIX=/api \
    RUST_BIND_HOST=0.0.0.0 \
    RUST_BIND_PORT=8000 \
    RUST_LOG=ielts_backend_rs=info,tower_http=info

EXPOSE 8000

USER appuser

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

CMD ["ielts-backend-rs"]
