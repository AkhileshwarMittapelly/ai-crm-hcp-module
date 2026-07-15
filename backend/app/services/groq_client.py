"""
Thin wrapper around the Groq chat-completions API (OpenAI-compatible).

Primary model: gemma2-9b-it (fast, cheap - good for structured
extraction / classification turns in the LangGraph loop).
Fallback model: llama-3.3-70b-versatile - used when the primary model
errors out, hits a rate limit, or returns output that fails JSON
validation on a structured-extraction call (bigger model, better at
following complex instructions).

See: https://console.groq.com/docs/models
"""
import json
import logging

from groq import Groq

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

_client = Groq(api_key=settings.groq_api_key, base_url=settings.groq_base_url)


def _call(model: str, messages: list[dict], temperature: float, json_mode: bool) -> str:
    kwargs = {}
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    completion = _client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=1024,
        **kwargs,
    )
    return completion.choices[0].message.content


def chat_completion(
    messages: list[dict],
    temperature: float = 0.3,
    json_mode: bool = False,
) -> str:
    """
    Calls the primary Groq model, and transparently falls back to the
    larger model on error or (for JSON calls) invalid JSON output.
    """
    try:
        content = _call(settings.groq_primary_model, messages, temperature, json_mode)
        if json_mode:
            json.loads(content)  # validate - raises on malformed JSON
        return content
    except Exception as primary_error:  # noqa: BLE001 - deliberately broad, we fall back
        logger.warning(
            "Primary model '%s' failed (%s); falling back to '%s'",
            settings.groq_primary_model, primary_error, settings.groq_fallback_model,
        )
        content = _call(settings.groq_fallback_model, messages, temperature, json_mode)
        if json_mode:
            json.loads(content)  # let this raise - nothing left to fall back to
        return content


def extract_json(messages: list[dict], temperature: float = 0.1) -> dict:
    raw = chat_completion(messages, temperature=temperature, json_mode=True)
    return json.loads(raw)
