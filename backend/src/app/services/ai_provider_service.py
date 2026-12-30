import asyncio
from typing import Any

import httpx

from backend.src.app.core.config import get_settings
from backend.src.app.core.constants import COHERE_PROVIDER, GEMINI_PROVIDER, GROQ_PROVIDER, HUGGINGFACE_PROVIDER, OPENROUTER_PROVIDER
from backend.src.app.core.errors import ExternalServiceError, NotConfiguredError
from backend.src.app.utils.json_utils import coerce_json_object

_client = None
_client_loop = None


def _get_client() -> httpx.AsyncClient:
    global _client, _client_loop
    try:
        current_loop = asyncio.get_running_loop()
    except RuntimeError:
        current_loop = None

    if _client is None or _client_loop is not current_loop:
        settings = get_settings()
        _client = httpx.AsyncClient(
            timeout=60.0,
            limits=httpx.Limits(max_connections=50, max_keepalive_connections=20),
            verify=settings.verify_ssl,
        )
        _client_loop = current_loop
    return _client

TRANSIENT_STATUS_CODES = {429, 500, 502, 503, 504}
OPENROUTER_DEFAULT_TIMEOUT_SECONDS = 90
OPENROUTER_FREE_TIMEOUT_SECONDS = 45

MODEL_OPTIONS: dict[str, list[str]] = {
    GROQ_PROVIDER: [
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
        "gemma2-9b-it",
        "openai/gpt-oss-120b",
    ],
    OPENROUTER_PROVIDER: [
        "openrouter/auto",
        "openrouter/free",
        "openai/gpt-oss-120b:free",
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "poolside/laguna-xs.2:free",
        "google/gemma-4-26b-a4b-it:free",
        "deepseek/deepseek-v4-flash:free",
        "z-ai/glm-4.5-air:free",
        "arcee-ai/trinity-large-thinking:free",
        "google/gemini-2.0-flash-001",
        "google/gemini-flash-1.5",
        "meta-llama/llama-3.3-70b-instruct",
        "anthropic/claude-3.5-haiku",
    ],
    GEMINI_PROVIDER: [
        "gemini-3-pro-preview",
        "gemini-2.5-pro",
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
        "gemini-flash-latest",
        "gemini-2.0-flash",
        "gemini-2.0-flash-lite",
    ],
    COHERE_PROVIDER: [
        "command-a-plus-05-2026",
        "command-a-03-2025",
        "command-r-plus-08-2024",
        "command-r-08-2024",
        "command-r7b-12-2024",
    ],
    HUGGINGFACE_PROVIDER: [
        "openai/gpt-oss-120b:cerebras",
        "CohereLabs/c4ai-command-r7b-12-2024:cohere",
        "deepseek-ai/DeepSeek-R1:fastest",
        "zai-org/GLM-4.5:novita",
        "Qwen/Qwen3-4B-Thinking-2507:novita",
        "Qwen/Qwen2.5-7B-Instruct-1M:nebius",
    ],
}


class TransientAIProviderError(ExternalServiceError):
    pass


class AIProviderService:
    def __init__(self, provider: str | None = None, model: str | None = None) -> None:
        self.settings = get_settings()
        self.provider = (provider or GROQ_PROVIDER).strip().lower()
        self.model = (model or self.default_model_for_provider(self.provider)).strip()

    def default_model_for_provider(self, provider: str) -> str:
        if provider == OPENROUTER_PROVIDER:
            return self.settings.openrouter_model
        if provider == GEMINI_PROVIDER:
            return self.settings.gemini_model
        if provider == COHERE_PROVIDER:
            return self.settings.cohere_model
        if provider == HUGGINGFACE_PROVIDER:
            return self.settings.huggingface_model
        return self.settings.groq_model

    def configured_models(self) -> dict[str, dict[str, str | bool | list[str]]]:
        return {
            GROQ_PROVIDER: {
                "configured": self.settings.groq_is_configured,
                "default_model": self.settings.groq_model,
                "options": model_options_for_provider(GROQ_PROVIDER, self.settings.groq_model),
            },
            OPENROUTER_PROVIDER: {
                "configured": self.settings.openrouter_is_configured,
                "default_model": self.settings.openrouter_model,
                "options": model_options_for_provider(OPENROUTER_PROVIDER, self.settings.openrouter_model),
            },
            GEMINI_PROVIDER: {
                "configured": self.settings.gemini_is_configured,
                "default_model": self.settings.gemini_model,
                "options": model_options_for_provider(GEMINI_PROVIDER, self.settings.gemini_model),
            },
            COHERE_PROVIDER: {
                "configured": self.settings.cohere_is_configured,
                "default_model": self.settings.cohere_model,
                "options": model_options_for_provider(COHERE_PROVIDER, self.settings.cohere_model),
            },
            HUGGINGFACE_PROVIDER: {
                "configured": self.settings.huggingface_is_configured,
                "default_model": self.settings.huggingface_model,
                "options": model_options_for_provider(HUGGINGFACE_PROVIDER, self.settings.huggingface_model),
            },
        }

    async def complete_json(self, system_prompt: str, user_prompt: str, max_tokens: int | None = None, pdf_base64: str | None = None) -> dict[str, Any]:
        if self.provider == OPENROUTER_PROVIDER:
            return await self._complete_openrouter(system_prompt, user_prompt, max_tokens=max_tokens)
        if self.provider == GEMINI_PROVIDER:
            return await self._complete_gemini(system_prompt, user_prompt, max_tokens=max_tokens, pdf_base64=pdf_base64)
        if self.provider == COHERE_PROVIDER:
            return await self._complete_cohere(system_prompt, user_prompt, max_tokens=max_tokens)
        if self.provider == HUGGINGFACE_PROVIDER:
            return await self._complete_huggingface(system_prompt, user_prompt, max_tokens=max_tokens)
        return await self._complete_groq(system_prompt, user_prompt, max_tokens=max_tokens)

    def _fallback_for_openrouter(self) -> "AIProviderService | None":
        if self.settings.gemini_is_configured:
            return AIProviderService(provider=GEMINI_PROVIDER, model=self.settings.gemini_model)
        if self.settings.groq_is_configured:
            return AIProviderService(provider=GROQ_PROVIDER, model=self.settings.groq_model)
        return None

    async def _complete_groq(self, system_prompt: str, user_prompt: str, max_tokens: int | None = None) -> dict[str, Any]:
        if not self.settings.groq_is_configured:
            raise NotConfiguredError("Groq is not configured. Set GROQ_API_KEY in .env.")

        from groq import APIStatusError, AsyncGroq

        client = AsyncGroq(api_key=self.settings.groq_api_key)
        payload = {
            "model": self.model,
            "temperature": self.settings.ai_temperature,
            "max_tokens": max_tokens or self.settings.ai_max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if groq_uses_json_mode(self.model):
            payload["response_format"] = {"type": "json_object"}
        for attempt in range(3):
            try:
                response = await client.chat.completions.create(**payload)
                break
            except APIStatusError as exc:
                if exc.status_code in TRANSIENT_STATUS_CODES and attempt < 2:
                    await asyncio.sleep(4 * (attempt + 1))
                    continue
                if exc.status_code in TRANSIENT_STATUS_CODES:
                    raise TransientAIProviderError(str(exc)) from exc
                raise
        content = response.choices[0].message.content or "{}"
        return coerce_json_object(content)

    async def _complete_openrouter(self, system_prompt: str, user_prompt: str, max_tokens: int | None = None) -> dict[str, Any]:
        if not self.settings.openrouter_is_configured:
            raise NotConfiguredError("OpenRouter is not configured. Set OPENROUTER_API_KEY in .env.")

        payload = {
            "model": self.model,
            "temperature": self.settings.ai_temperature,
            "max_tokens": max_tokens or self.settings.ai_max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if openrouter_uses_json_mode(self.model):
            payload["response_format"] = {"type": "json_object"}
        headers = {
            "Authorization": f"Bearer {self.settings.openrouter_api_key}",
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": self.settings.app_name,
        }
        last_status: int | None = None
        last_detail = ""
        is_free_model = openrouter_is_free_model(self.model)
        timeout = openrouter_timeout_for_model(self.model)
        client = _get_client()
        for attempt in range(3):
            try:
                response = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=timeout,
                )
            except httpx.TimeoutException as exc:
                last_detail = str(exc)
                if attempt < 2:
                    await asyncio.sleep(1.5 * (attempt + 1))
                    continue
                raise TransientAIProviderError(
                    "OpenRouter timed out. The app will try another configured AI provider."
                ) from exc

            last_status = response.status_code
            if response.status_code == 429 and is_free_model:
                detail = extract_provider_error(response.json()) if response.headers.get("content-type", "").startswith("application/json") else None
                raise TransientAIProviderError(
                    "OpenRouter free model is rate-limited or at capacity (429) "
                    f"for {self.model}: {detail or response.text[:300]}"
                )

            if response.status_code in TRANSIENT_STATUS_CODES:
                last_detail = response.text[:300]
                if attempt < 2:
                    await asyncio.sleep(5 * (attempt + 1))
                    continue
                detail = extract_provider_error(response.json()) if response.headers.get("content-type", "").startswith("application/json") else None
                raise TransientAIProviderError(
                    f"OpenRouter returned {response.status_code}: {detail or last_detail}"
                )

            if response.status_code >= 400:
                detail = extract_provider_error(response.json()) if response.headers.get("content-type", "").startswith("application/json") else None
                raise ExternalServiceError(
                    f"OpenRouter rejected the request ({response.status_code}): {detail or response.text[:300]} "
                    "Check OPENROUTER_MODEL and OPENROUTER_API_KEY."
                )
            break
        else:
            raise TransientAIProviderError(
                f"OpenRouter failed after retries ({last_status}): {last_detail}"
            )
        data = response.json()
        content = extract_openai_compatible_content(data, "OpenRouter")
        return coerce_json_object(content)

    async def _complete_huggingface(self, system_prompt: str, user_prompt: str, max_tokens: int | None = None) -> dict[str, Any]:
        if not self.settings.huggingface_is_configured:
            raise NotConfiguredError("Hugging Face is not configured. Set HUGGING_FACE_API_KEY in .env.")

        payload = {
            "model": self.model,
            "temperature": self.settings.ai_temperature,
            "max_tokens": max_tokens or self.settings.ai_max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        if huggingface_uses_json_mode(self.model):
            payload["response_format"] = {"type": "json_object"}
        data = await post_json_with_retries(
            url="https://router.huggingface.co/v1/chat/completions",
            provider_name="Hugging Face",
            headers={"Authorization": f"Bearer {self.settings.huggingface_api_key}"},
            payload=payload,
            timeout=90,
        )
        content = extract_openai_compatible_content(data, "Hugging Face")
        return coerce_json_object(content)

    async def _complete_gemini(self, system_prompt: str, user_prompt: str, max_tokens: int | None = None, pdf_base64: str | None = None) -> dict[str, Any]:
        if not self.settings.gemini_is_configured:
            raise NotConfiguredError("Gemini is not configured. Set GEMINI_API_KEY in .env.")

        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )
        headers = {"x-goog-api-key": self.settings.gemini_api_key}
        
        parts = [{"text": user_prompt}]
        if pdf_base64:
            parts.append({
                "inlineData": {
                    "mimeType": "application/pdf",
                    "data": pdf_base64
                }
            })
            
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "temperature": self.settings.ai_temperature,
                "maxOutputTokens": gemini_max_output_tokens(self.model, max_tokens or self.settings.ai_max_tokens),
                "responseMimeType": "application/json",
            },
        }
        thinking_config = gemini_thinking_config(self.model)
        if thinking_config:
            payload["generationConfig"]["thinkingConfig"] = thinking_config
        client = _get_client()
        for attempt in range(4):
            try:
                response = await client.post(url, headers=headers, json=payload, timeout=75)
            except httpx.TimeoutException as exc:
                if attempt < 3:
                    import random
                    await asyncio.sleep(2.0 * (attempt + 1) + random.uniform(0.1, 0.8))
                    continue
                raise TransientAIProviderError("Gemini timed out.") from exc
            if response.status_code in TRANSIENT_STATUS_CODES:
                if attempt < 3:
                    import random
                    sleep_time = (3 ** attempt) + random.uniform(0.5, 2.0)
                    await asyncio.sleep(sleep_time)
                    continue
                raise TransientAIProviderError(
                    f"Gemini returned {response.status_code}: {response.text[:300]}"
                )
            response.raise_for_status()
            break
        data = response.json()
        content = extract_gemini_content(data, self.model)
        return coerce_json_object(content)

    async def _complete_cohere(self, system_prompt: str, user_prompt: str, max_tokens: int | None = None) -> dict[str, Any]:
        if not self.settings.cohere_is_configured:
            raise NotConfiguredError("Cohere is not configured. Set COHERE_API_KEY in .env.")

        data = await post_json_with_retries(
            url="https://api.cohere.com/v2/chat",
            provider_name="Cohere",
            headers={
                "Authorization": f"Bearer {self.settings.cohere_api_key}",
                "X-Client-Name": self.settings.app_name,
            },
            payload={
                "model": self.model,
                "temperature": self.settings.ai_temperature,
                "max_tokens": max_tokens or self.settings.ai_max_tokens,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=90,
        )
        content = extract_cohere_content(data)
        return coerce_json_object(content)


def extract_openai_compatible_content(data: dict[str, Any], provider_name: str) -> str:
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices:
        detail = extract_provider_error(data) or f"{provider_name} returned an unexpected response."
        raise ExternalServiceError(detail)

    first_choice = choices[0]
    if not isinstance(first_choice, dict):
        raise ExternalServiceError(f"{provider_name} returned an unexpected choice format.")

    message = first_choice.get("message")
    if isinstance(message, dict):
        content = message.get("content")
        if isinstance(content, str) and content.strip():
            return content

    text = first_choice.get("text")
    if isinstance(text, str) and text.strip():
        return text

    raise ExternalServiceError(f"{provider_name} returned an empty response.")


def extract_cohere_content(data: dict[str, Any]) -> str:
    message = data.get("message")
    if isinstance(message, dict):
        content = message.get("content")
        if isinstance(content, list):
            chunks = [
                item.get("text", "")
                for item in content
                if isinstance(item, dict) and isinstance(item.get("text"), str)
            ]
            text = "".join(chunks).strip()
            if text:
                return text
        if isinstance(content, str) and content.strip():
            return content
    detail = extract_provider_error(data) or "Cohere returned an unexpected response."
    raise ExternalServiceError(detail)


def gemini_thinking_config(model: str) -> dict[str, int] | None:
    normalized = model.lower()
    if not normalized.startswith("gemini-2.5"):
        return None
    if "pro" in normalized:
        return {"thinkingBudget": 128}
    return {"thinkingBudget": 0}


def gemini_max_output_tokens(model: str, requested_tokens: int) -> int:
    normalized = model.lower()
    if normalized.startswith("gemini-2.5") and "pro" in normalized:
        return max(requested_tokens, 8192)
    return requested_tokens


def extract_gemini_content(data: dict[str, Any], model: str) -> str:
    prompt_feedback = data.get("promptFeedback")
    if isinstance(prompt_feedback, dict) and prompt_feedback.get("blockReason"):
        raise ExternalServiceError(f"Gemini blocked the prompt ({prompt_feedback.get('blockReason')}).")

    candidates = data.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise ExternalServiceError("Gemini returned no candidates.")

    first = candidates[0]
    if not isinstance(first, dict):
        raise ExternalServiceError("Gemini returned an unexpected candidate format.")

    content = first.get("content")
    if isinstance(content, dict):
        parts = content.get("parts")
        if isinstance(parts, list):
            text_parts = [
                part.get("text", "")
                for part in parts
                if isinstance(part, dict) and isinstance(part.get("text"), str)
            ]
            text = "".join(text_parts).strip()
            if text:
                return text

    finish_reason = first.get("finishReason") or "unknown"
    if finish_reason == "MAX_TOKENS":
        raise TransientAIProviderError(
            f"Gemini {model} reached MAX_TOKENS before producing JSON. "
            "Use Flash/Lite for extraction, or reduce candidates/output length."
        )
    if finish_reason in {"SAFETY", "PROHIBITED_CONTENT", "RECITATION"}:
        raise ExternalServiceError(f"Gemini stopped generation due to {finish_reason}.")
    raise ExternalServiceError(f"Gemini returned no text parts (finishReason={finish_reason}).")


def extract_provider_error(data: dict[str, Any]) -> str | None:
    error = data.get("error")
    if isinstance(error, dict):
        message = error.get("message") or error.get("detail")
        if isinstance(message, str) and message.strip():
            return message
    if isinstance(error, str) and error.strip():
        return error
    message = data.get("message")
    if isinstance(message, str) and message.strip():
        return message
    return None


async def post_json_with_retries(
    url: str,
    provider_name: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    timeout: float,
) -> dict[str, Any]:
    client = _get_client()
    for attempt in range(4):
        try:
            response = await client.post(url, headers=headers, json=payload, timeout=timeout)
        except httpx.TimeoutException as exc:
            if attempt < 3:
                import random
                await asyncio.sleep(2.0 * (attempt + 1) + random.uniform(0.1, 0.8))
                continue
            raise TransientAIProviderError(f"{provider_name} timed out.") from exc

        if response.status_code in TRANSIENT_STATUS_CODES:
            if attempt < 3:
                import random
                sleep_time = (3 ** attempt) + random.uniform(0.5, 2.0)
                await asyncio.sleep(sleep_time)
                continue
            detail = extract_provider_error(response.json()) if response.headers.get("content-type", "").startswith("application/json") else None
            raise TransientAIProviderError(
                f"{provider_name} returned {response.status_code}: {detail or response.text[:300]}"
            )

        if response.status_code >= 400:
            detail = extract_provider_error(response.json()) if response.headers.get("content-type", "").startswith("application/json") else None
            raise ExternalServiceError(
                f"{provider_name} rejected the request ({response.status_code}): {detail or response.text[:300]}"
            )
        return response.json()
    raise TransientAIProviderError(f"{provider_name} failed after retries.")


def model_options_for_provider(provider: str, default_model: str) -> list[str]:
    options = MODEL_OPTIONS.get(provider, []).copy()
    if default_model and default_model not in options:
        options.insert(0, default_model)
    return options


def openrouter_uses_json_mode(model: str) -> bool:
    return not openrouter_is_free_model(model)


def openrouter_is_free_model(model: str) -> bool:
    return model.strip().lower().endswith(":free")


def openrouter_timeout_for_model(model: str) -> int:
    return OPENROUTER_FREE_TIMEOUT_SECONDS if openrouter_is_free_model(model) else OPENROUTER_DEFAULT_TIMEOUT_SECONDS


def huggingface_uses_json_mode(model: str) -> bool:
    lowered = model.strip().lower()
    return not any(label in lowered for label in ["deepseek-r1", "thinking"])


def groq_uses_json_mode(model: str) -> bool:
    normalized = model.strip()
    return normalized in {"llama-3.3-70b-versatile", "llama-3.1-8b-instant", "gemma2-9b-it"}
