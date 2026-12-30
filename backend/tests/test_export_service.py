import json
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from backend.src.app.core.config import Settings
from backend.src.app.core.errors import ExternalServiceError, NotConfiguredError
from backend.src.app.services.export_service import ArticleExportService


def _make_export_service() -> ArticleExportService:
    mock_articles = MagicMock()
    mock_articles.get.return_value = {
        "id": "00000000-0000-0000-0000-000000000001",
        "title": "Climate & Urban Resilience",
        "content": "Cities must adapt to extreme heatwaves.\n\nGreen corridors lower surface temperatures.",
        "topic": "Environment",
        "word_count": 12,
        "reading_time_minutes": 1,
    }
    mock_jobs = MagicMock()
    mock_jobs.list_candidates.return_value = [
        {
            "word_or_phrase": "resilience",
            "part_of_speech": "noun",
            "priority_score": 8,
            "simple_explanation": "ability to recover from difficulty",
            "original_sentence": "Cities must adapt to extreme heatwaves.",
            "paraphrases": ["adaptability"],
            "collocations": ["urban resilience"],
        }
    ]
    mock_jobs.get_latest_questions_job.return_value = {
        "result_json": {
            "questions": [
                {
                    "id": 1,
                    "type": "true_false_not_given",
                    "question_text": "Green corridors reduce surface temperatures.",
                    "choices": ["True", "False", "Not Given"],
                    "correct_answer": "True",
                    "explanation": "The second paragraph states green corridors lower surface temperatures.",
                }
            ]
        }
    }
    return ArticleExportService(mock_articles, mock_jobs)


def test_build_pdf_includes_quiz_when_available() -> None:
    service = _make_export_service()
    pdf_bytes, filename = service.build_pdf("00000000-0000-0000-0000-000000000001")

    assert filename == "climate-urban-resilience.pdf"
    assert pdf_bytes.startswith(b"%PDF-")


def test_google_drive_upload_requires_configuration() -> None:
    service = _make_export_service()
    service.settings = Settings(_env_file=None, GOOGLE_DRIVE_FOLDER_ID="", GOOGLE_SERVICE_ACCOUNT_FILE="")

    with pytest.raises(NotConfiguredError):
        service.upload_pdf_to_google_drive("00000000-0000-0000-0000-000000000001")


def test_google_drive_upload_succeeds_and_translates_http_errors() -> None:
    from googleapiclient.errors import HttpError

    service = _make_export_service()
    service.settings = Settings(
        _env_file=None,
        GOOGLE_DRIVE_FOLDER_ID="folder-123",
        GOOGLE_SERVICE_ACCOUNT_JSON=json.dumps({"type": "service_account", "client_email": "bot@example.com"}),
    )

    fake_creds = MagicMock()
    fake_drive = MagicMock()
    fake_drive.files.return_value.create.return_value.execute.return_value = {
        "id": "drive-file-1",
        "name": "climate-urban-resilience.pdf",
        "webViewLink": "https://drive.google.com/file/d/drive-file-1/view",
    }

    with (
        patch("google.oauth2.service_account.Credentials.from_service_account_info", return_value=fake_creds),
        patch("googleapiclient.discovery.build", return_value=fake_drive),
    ):
        result = service.upload_pdf_to_google_drive("00000000-0000-0000-0000-000000000001")

    assert result["id"] == "drive-file-1"
    assert result["webViewLink"].startswith("https://drive.google.com")

    fake_drive.files.return_value.create.return_value.execute.side_effect = HttpError(
        resp=SimpleNamespace(status=404, reason="Not Found"),
        content=b"not found",
    )
    with (
        patch("google.oauth2.service_account.Credentials.from_service_account_info", return_value=fake_creds),
        patch("googleapiclient.discovery.build", return_value=fake_drive),
        pytest.raises(ExternalServiceError, match="not found or is not shared"),
    ):
        service.upload_pdf_to_google_drive("00000000-0000-0000-0000-000000000001")

    fake_drive.files.return_value.create.return_value.execute.side_effect = HttpError(
        resp=SimpleNamespace(status=403, reason="Forbidden"),
        content=b"forbidden",
    )
    with (
        patch("google.oauth2.service_account.Credentials.from_service_account_info", return_value=fake_creds),
        patch("googleapiclient.discovery.build", return_value=fake_drive),
        pytest.raises(ExternalServiceError, match="does not allow"),
    ):
        service.upload_pdf_to_google_drive("00000000-0000-0000-0000-000000000001")
