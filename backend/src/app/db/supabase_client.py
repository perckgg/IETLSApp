from functools import lru_cache
from typing import Any

from supabase import Client, create_client

from backend.src.app.core.config import get_settings
from backend.src.app.core.errors import NotConfiguredError
from backend.src.app.core.ssl import install_platform_truststore


def _require_supabase_config() -> tuple[str, str]:
    settings = get_settings()
    if not settings.supabase_is_configured:
        raise NotConfiguredError(
            "Supabase is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in .env."
        )
    return settings.supabase_url, settings.supabase_service_role_key


@lru_cache
def get_supabase_service_client() -> Client:
    install_platform_truststore()
    url, key = _require_supabase_config()
    settings = get_settings()
    if not settings.verify_ssl:
        import httpx
        from supabase import ClientOptions
        custom_client = httpx.Client(verify=False)
        return create_client(url, key, options=ClientOptions(httpx_client=custom_client))
    return create_client(url, key)


def response_data(response: Any) -> Any:
    if hasattr(response, "data"):
        return response.data
    return response


def first_or_none(response: Any) -> dict[str, Any] | None:
    data = response_data(response)
    if isinstance(data, list):
        return data[0] if data else None
    if isinstance(data, dict):
        return data
    return None
