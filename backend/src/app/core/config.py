import json
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = Field("development", alias="APP_ENV")
    app_name: str = Field("ielts-reading-coach", alias="APP_NAME")
    api_prefix: str = Field("/api", alias="API_PREFIX")
    backend_cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:8501", "http://127.0.0.1:8501"],
        alias="BACKEND_CORS_ORIGINS",
    )

    supabase_url: str = Field("", alias="SUPABASE_URL")
    supabase_anon_key: str = Field("", alias="SUPABASE_ANON_KEY")
    supabase_service_role_key: str = Field("", alias="SUPABASE_SERVICE_ROLE_KEY")
    supabase_default_user_id: str = Field(
        "00000000-0000-0000-0000-000000000000",
        alias="SUPABASE_DEFAULT_USER_ID",
    )
    supabase_jwt_secret: str = Field("", alias="SUPABASE_JWT_SECRET")

    groq_api_key: str = Field("", alias="GROQ_API_KEY")
    groq_model: str = Field("llama-3.3-70b-versatile", alias="GROQ_MODEL")
    ai_temperature: float = Field(0.2, validation_alias=AliasChoices("AI_TEMPERATURE", "GROQ_TEMPERATURE"))
    ai_max_tokens: int = Field(4096, validation_alias=AliasChoices("AI_MAX_TOKENS", "GROQ_MAX_TOKENS"))
    max_article_chars_for_ai: int = Field(16000, alias="MAX_ARTICLE_CHARS_FOR_AI")

    gemini_api_key: str = Field("", alias="GEMINI_API_KEY")
    gemini_model: str = Field("gemini-flash-latest", alias="GEMINI_MODEL")
    openrouter_api_key: str = Field("", alias="OPENROUTER_API_KEY")
    openrouter_model: str = Field("openrouter/free", alias="OPENROUTER_MODEL")
    cohere_api_key: str = Field("", alias="COHERE_API_KEY")
    cohere_model: str = Field("command-a-plus-05-2026", alias="COHERE_MODEL")
    huggingface_api_key: str = Field("", alias="HUGGING_FACE_API_KEY")
    huggingface_model: str = Field("openai/gpt-oss-120b:cerebras", alias="HUGGING_FACE_MODEL")

    dictionary_provider: str = Field("dictionaryapi_dev", alias="DICTIONARY_PROVIDER")
    dictionary_api_base_url: str = Field(
        "https://api.dictionaryapi.dev/api/v2/entries/en",
        alias="DICTIONARY_API_BASE_URL",
    )

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @property
    def groq_temperature(self) -> float:
        return self.ai_temperature

    @property
    def groq_max_tokens(self) -> int:
        return self.ai_max_tokens

    @property
    def supabase_is_configured(self) -> bool:
        return all(
            [
                self.supabase_url,
                self.supabase_service_role_key,
                "your-project" not in self.supabase_url,
                "your-service-role-key" not in self.supabase_service_role_key,
            ]
        )

    @property
    def supabase_jwt_secret_is_configured(self) -> bool:
        return bool(self.supabase_jwt_secret and "your-jwt-secret" not in self.supabase_jwt_secret)

    @property
    def groq_is_configured(self) -> bool:
        return bool(self.groq_api_key and "your-groq-api-key" not in self.groq_api_key)

    @property
    def gemini_is_configured(self) -> bool:
        return bool(self.gemini_api_key and "your-gemini-api-key" not in self.gemini_api_key)

    @property
    def openrouter_is_configured(self) -> bool:
        return bool(self.openrouter_api_key and "your_api_key_here" not in self.openrouter_api_key)

    @property
    def cohere_is_configured(self) -> bool:
        return bool(self.cohere_api_key and "your-cohere-api-key" not in self.cohere_api_key)

    @property
    def huggingface_is_configured(self) -> bool:
        return bool(
            self.huggingface_api_key
            and "your-hugging-face-api-key" not in self.huggingface_api_key
            and "your-huggingface-api-key" not in self.huggingface_api_key
        )

    google_drive_folder_id: str = Field("", alias="GOOGLE_DRIVE_FOLDER_ID")
    google_service_account_file: str = Field("", alias="GOOGLE_SERVICE_ACCOUNT_FILE")
    google_service_account_json: str = Field("", alias="GOOGLE_SERVICE_ACCOUNT_JSON")
    verify_ssl: bool = Field(True, alias="VERIFY_SSL")

    @property
    def google_drive_is_configured(self) -> bool:
        return bool(
            self.google_drive_folder_id
            and (
                self.google_service_account_file
                or self.google_service_account_json
            )
            and "your-google-drive-folder-id" not in self.google_drive_folder_id
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


SettingsDep = Annotated[Settings, Depends(get_settings)]
