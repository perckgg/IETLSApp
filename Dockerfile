# ───────────────────────────────────────────────────────
#  IELTSApp Backend – multi-stage Docker build
# ───────────────────────────────────────────────────────
#  Python 3.12 slim · FastAPI + Uvicorn
# ───────────────────────────────────────────────────────

# ── Stage 1: builder ──────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# System deps for building native wheels (spaCy, reportlab, etc.)
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc g++ && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install Python deps into a dedicated prefix so we can copy them cleanly
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ── Stage 2: runtime ─────────────────────────────────
FROM python:3.12-slim AS runtime

LABEL maintainer="IELTSApp Team"
LABEL description="IELTS Reading Coach – FastAPI Backend"

# Install curl for healthcheck + create non-root user
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/* && \
    groupadd --gid 1000 appuser && \
    useradd --uid 1000 --gid appuser --create-home appuser

WORKDIR /app

# Copy installed Python packages from builder
COPY --from=builder /install /usr/local

# Copy application source code
COPY backend/ ./backend/

# Ensure the package is importable (the project uses `backend.src.app…` imports)
# Nothing else from the repo root is needed at runtime.

# Runtime env defaults (override via docker run --env / docker-compose)
ENV APP_ENV=production \
    APP_NAME=ielts-reading-coach \
    API_PREFIX=/api \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Expose the default Uvicorn port
EXPOSE 8000

# Switch to non-root user
USER appuser

# Health-check (uses the /api/health endpoint)
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/api/health || exit 1

# Start Uvicorn
CMD ["uvicorn", "backend.src.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
