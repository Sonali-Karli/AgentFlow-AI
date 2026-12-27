
from __future__ import annotations

from typing import List, Dict, Optional

from config import settings, logger

_client = None


class LLMError(Exception):
    pass


def _get_client():
    global _client

    if _client is not None:
        return _client

    if settings.demo_mode:
        return None

    try:
        from openai import OpenAI

        _client = OpenAI(
            api_key=settings.GROQ_API_KEY,
            base_url="https://api.groq.com/openai/v1",
        )
        return _client

    except Exception as exc:
        logger.error(f"Failed to initialize Groq client: {exc}")
        return None


def chat_completion(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.4,
    max_tokens: int = 1500,
    model: Optional[str] = None,
) -> str:

    if settings.demo_mode:
        return "Demo Mode: Please configure your Groq API key."

    client = _get_client()

    if client is None:
        raise LLMError("Could not initialize the Groq client. Check your API key.")

    try:
        response = client.chat.completions.create(
            model=model or settings.DEFAULT_MODEL,
            temperature=temperature,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

        return response.choices[0].message.content or ""

    except Exception as exc:
        logger.error(f"Groq chat request failed: {exc}")
        raise LLMError(f"The AI model request failed: {exc}") from exc


def chat_with_history(
    system_prompt: str,
    history: List[Dict[str, str]],
    temperature: float = 0.4,
    max_tokens: int = 1500,
    model: Optional[str] = None,
) -> str:

    if settings.demo_mode:
        return "Demo Mode: Please configure your Groq API key."

    client = _get_client()

    if client is None:
        raise LLMError("Could not initialize the Groq client. Check your API key.")

    messages = [{"role": "system", "content": system_prompt}] + history

    try:
        response = client.chat.completions.create(
            model=model or settings.DEFAULT_MODEL,
            temperature=temperature,
            max_tokens=max_tokens,
            messages=messages,
        )

        return response.choices[0].message.content or ""

    except Exception as exc:
        logger.error(f"Groq chat request failed: {exc}")
        raise LLMError(f"The AI model request failed: {exc}") from exc


def get_embedding(text: str) -> Optional[List[float]]:
    # Groq chat API does not provide the OpenAI embeddings endpoint.
    # Return None so callers can use their fallback search strategy.
    return None
