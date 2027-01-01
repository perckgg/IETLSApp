"""Settings read from the environment. Names follow DEPLOYMENT_PLAN.md, section 3."""

from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["dev", "test", "staging", "production"] = "dev"
    # Holds a password, so it must never show up in a log or a traceback.
    database_url: SecretStr
    image_tag: str = "dev"
