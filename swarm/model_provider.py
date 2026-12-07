"""Minimal, dependency-free Gemini Interactions API adapter.

The API key is read only from the server environment and is never returned
by health/configuration endpoints.
"""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ModelProviderError(RuntimeError):
    """Raised when a configured model provider cannot complete a request."""


def is_configured() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


def provider_status() -> dict:
    return {
        "provider": "gemini" if is_configured() else None,
        "configured": is_configured(),
        "model": os.getenv("GEMINI_MODEL", "gemini-3.8-flash") if is_configured() else None,
        "mode": "live" if is_configured() else "simulation",
    }


def generate_text(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ModelProviderError("Gemini is not configured. Set GEMINI_API_KEY in the server environment.")

    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    payload = json.dumps({
        "model": model,
        "input": prompt,
        "store": False,
    }).encode("utf-8")
    request = Request(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=45) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1200]
        raise ModelProviderError(f"Gemini API returned HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError) as exc:
        raise ModelProviderError(f"Could not reach Gemini API: {exc}") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ModelProviderError("Gemini returned an unreadable response.") from exc

    if result.get("status") == "failed":
        raise ModelProviderError("Gemini interaction failed: " + json.dumps(result.get("errors", []))[:1000])

    chunks = []
    for step in result.get("steps", []):
        if step.get("type") == "model_output":
            for part in step.get("content", []):
                if part.get("type") == "text" and part.get("text"):
                    chunks.append(part["text"])
    output = result.get("output_text") or "\n".join(chunks)
    if not output.strip():
        raise ModelProviderError("Gemini returned no text output.")
    return output.strip()
