"""Tiny OpenAI-compatible client with a mock switch for tests.

Set NOBS_AI_MOCK=1 to skip the network. Tests pass a mock_response instead.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Callable


MockFn = Callable[[str, str], str]


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def complete(
    system: str,
    user: str,
    *,
    mock_response: str | None = None,
    mock_fn: MockFn | None = None,
    temperature: float = 0.2,
) -> str:
    """Return model text. Uses a mock when asked, otherwise calls the API."""
    if mock_fn is not None:
        return mock_fn(system, user)
    if mock_response is not None:
        return mock_response
    if _env("NOBS_AI_MOCK") == "1":
        raise RuntimeError(
            "NOBS_AI_MOCK=1 but no mock_response was provided. "
            "Tests should pass mock_response or mock_fn."
        )

    api_key = _env("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Copy .env.example to .env, or run with a mock."
        )

    base_url = _env("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = _env("OPENAI_MODEL", "gpt-4o-mini")
    payload = {
        "model": model,
        "temperature": temperature,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    request = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"LLM request failed ({exc.code}): {detail}") from exc

    try:
        return body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"Unexpected LLM response: {body}") from exc


def parse_json_object(text: str) -> dict[str, Any]:
    """Parse a JSON object from model text, including fenced blocks."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object from the model")
    return data
