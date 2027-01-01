"""FastAPI app. Run with: uvicorn quest.api.main:create_app --factory"""

import logging

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from quest.config import Settings
from quest.db import make_engine

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = make_engine(settings.database_url.get_secret_value())
    app = FastAPI(title="Daily quest API")

    @app.get("/api/health")
    def health() -> JSONResponse:
        """For monitoring only. Reads the database; never calls Gemini or Discord."""
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1 FROM alembic_version"))
        except SQLAlchemyError as error:
            # The class name only: the full text can hold the connection details.
            logger.error("health check cannot read the database: %s", type(error).__name__)
            return JSONResponse(
                status_code=503,
                content={
                    "data": None,
                    "error": {
                        "code": "DATABASE_UNAVAILABLE",
                        "message": "The database cannot be read.",
                    },
                },
            )
        return JSONResponse(
            {"data": {"status": "ok", "version": settings.image_tag}, "error": None}
        )

    return app
