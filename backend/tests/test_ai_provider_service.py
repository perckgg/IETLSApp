import pytest

from backend.src.app.core.errors import ExternalServiceError
from backend.src.app.services.ai_provider_service import (
    extract_cohere_content,
    extract_gemini_content,
    extract_openai_compatible_content,
    gemini_max_output_tokens,
    gemini_thinking_config,
    groq_uses_json_mode,
    huggingface_uses_json_mode,
    model_options_for_provider,
    openrouter_is_free_model,
    openrouter_timeout_for_model,
    openrouter_uses_json_mode,
    TransientAIProviderError,
)
from backend.src.app.core.constants import GEMINI_PROVIDER


def test_extract_openai_compatible_content_reads_choices() -> None:
    data = {"choices": [{"message": {"content": "{\"ok\": true}"}}]}

    assert extract_openai_compatible_content(data, "OpenRouter") == "{\"ok\": true}"


def test_extract_openai_compatible_content_surfaces_provider_error() -> None:
    data = {"error": {"message": "No endpoints found for this model."}}

    with pytest.raises(ExternalServiceError, match="No endpoints found"):
        extract_openai_compatible_content(data, "OpenRouter")


def test_openrouter_free_models_skip_json_mode() -> None:
    assert not openrouter_uses_json_mode("openai/gpt-oss-120b:free")
    assert openrouter_uses_json_mode("openai/gpt-oss-120b")


def test_gemini_options_include_current_paid_models() -> None:
    options = model_options_for_provider(GEMINI_PROVIDER, "gemini-2.5-flash")

    assert options[:4] == [
        "gemini-3-pro-preview",
        "gemini-2.5-pro",
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
    ]
    assert "gemini-1.5-flash" not in options


def test_openrouter_free_model_policy_is_fast_fail() -> None:
    assert openrouter_is_free_model("moonshotai/kimi-k2.6:free")
    assert not openrouter_is_free_model("moonshotai/kimi-k2.6")
    assert openrouter_timeout_for_model("moonshotai/kimi-k2.6:free") < openrouter_timeout_for_model(
        "moonshotai/kimi-k2.6"
    )


def test_groq_gpt_oss_skips_enforced_json_mode() -> None:
    assert groq_uses_json_mode("llama-3.3-70b-versatile")
    assert not groq_uses_json_mode("openai/gpt-oss-120b")


def test_extract_cohere_content_reads_text_parts() -> None:
    data = {"message": {"content": [{"type": "text", "text": "{\"ok\": true}"}]}}

    assert extract_cohere_content(data) == "{\"ok\": true}"


def test_huggingface_reasoning_models_skip_json_mode() -> None:
    assert not huggingface_uses_json_mode("deepseek-ai/DeepSeek-R1:fastest")
    assert not huggingface_uses_json_mode("Qwen/Qwen3-4B-Thinking-2507:novita")
    assert huggingface_uses_json_mode("Qwen/Qwen2.5-7B-Instruct-1M:nebius")


def test_gemini_25_thinking_budget_is_constrained_for_extraction() -> None:
    assert gemini_thinking_config("gemini-2.5-pro") == {"thinkingBudget": 128}
    assert gemini_thinking_config("gemini-2.5-flash") == {"thinkingBudget": 0}
    assert gemini_thinking_config("gemini-2.0-flash") is None


def test_gemini_pro_uses_larger_output_budget() -> None:
    assert gemini_max_output_tokens("gemini-2.5-pro", 4096) == 8192
    assert gemini_max_output_tokens("gemini-2.5-flash-lite", 4096) == 4096


def test_extract_gemini_content_reports_max_tokens_without_key_error() -> None:
    data = {"candidates": [{"content": {"role": "model"}, "finishReason": "MAX_TOKENS"}]}

    with pytest.raises(TransientAIProviderError, match="MAX_TOKENS"):
        extract_gemini_content(data, "gemini-2.5-pro")


def test_extract_gemini_content_reads_text_parts() -> None:
    data = {"candidates": [{"content": {"parts": [{"text": "{\"ok\": true}"}]}, "finishReason": "STOP"}]}

    assert extract_gemini_content(data, "gemini-2.5-flash") == "{\"ok\": true}"
