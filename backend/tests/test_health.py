import logging

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from quest.api.main import create_app
from quest.config import Settings


def client(database_url: str) -> TestClient:
    settings = Settings(app_env="test", database_url=SecretStr(database_url), image_tag="abc123")
    return TestClient(create_app(settings))


def test_health_reports_the_commit(database_url: str) -> None:
    response = client(database_url).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"data": {"status": "ok", "version": "abc123"}, "error": None}


def test_health_is_503_without_a_database_and_hides_the_password(
    caplog: pytest.LogCaptureFixture,
) -> None:
    url = "postgresql+psycopg://quest:very-secret@127.0.0.1:1/none"
    with caplog.at_level(logging.DEBUG):
        response = client(url).get("/api/health")
    assert response.status_code == 503
    assert response.json()["data"] is None
    assert response.json()["error"]["code"] == "DATABASE_UNAVAILABLE"
    assert "very-secret" not in caplog.text + response.text


def test_health_is_503_before_the_first_migration(empty_database_url: str) -> None:
    assert client(empty_database_url).get("/api/health").status_code == 503


def test_settings_do_not_print_the_password() -> None:
    settings = Settings(database_url=SecretStr("postgresql+psycopg://quest:very-secret@db/x"))
    assert "very-secret" not in repr(settings)
