from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.src.app.api import (
    routes_ai,
    routes_articles,
    routes_dictionary,
    routes_profile,
    routes_progress,
    routes_reviews,
    routes_teacher,
    routes_vocabulary,
)
from backend.src.app.core.config import get_settings
from backend.src.app.core.ssl import install_platform_truststore

install_platform_truststore()

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.backend_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get(f"{settings.api_prefix}/health")
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name}


app.include_router(routes_articles.router, prefix=settings.api_prefix)
app.include_router(routes_dictionary.router, prefix=settings.api_prefix)
app.include_router(routes_vocabulary.router, prefix=settings.api_prefix)
app.include_router(routes_reviews.router, prefix=settings.api_prefix)
app.include_router(routes_ai.router, prefix=settings.api_prefix)
app.include_router(routes_progress.router, prefix=settings.api_prefix)
app.include_router(routes_profile.router, prefix=settings.api_prefix)
app.include_router(routes_teacher.router, prefix=settings.api_prefix)
