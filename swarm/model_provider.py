"""Minimal, dependency-free Gemini Interactions API adapter.

The API key is read only from the server environment and is never returned
by health/configuration endpoints. Transient provider/network failures receive
a small, bounded retry budget with exponential backoff.
"""
import json
import os
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


RETRYABLE_HTTP_STATUS = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = 3
BASE_RETRY_DELAY_SECONDS = 1.0
MAX_RETRY_DELAY_SECONDS = 8.0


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


def _retry_after_seconds(error: HTTPError):
    """Return a bounded Retry-After delay, supporting seconds and HTTP dates."""
    value = error.headers.get("Retry-After") if error.headers else None
    if not value:
        return None
    try:
        return max(0.0, min(float(value), MAX_RETRY_DELAY_SECONDS))
    except (TypeError, ValueError):
        try:
            retry_at = parsedate_to_datetime(value)
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=timezone.utc)
            seconds = (retry_at - datetime.now(timezone.utc)).total_seconds()
            return max(0.0, min(seconds, MAX_RETRY_DELAY_SECONDS))
        except (TypeError, ValueError, OverflowError):
            return None


def _backoff(attempt: int, retry_after=None):
    if retry_after is not None:
        delay = retry_after
    else:
        delay = min(BASE_RETRY_DELAY_SECONDS * (2 ** (attempt - 1)), MAX_RETRY_DELAY_SECONDS)
        delay = random.uniform(delay * 0.75, delay * 1.25)
    time.sleep(min(delay, MAX_RETRY_DELAY_SECONDS))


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

    result = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with urlopen(request, timeout=45) as response:
                result = json.loads(response.read().decode("utf-8"))
            break
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:1200]
            if exc.code in RETRYABLE_HTTP_STATUS and attempt < MAX_ATTEMPTS:
                _backoff(attempt, _retry_after_seconds(exc))
                continue
            suffix = f" after {attempt} attempts" if attempt > 1 else ""
            raise ModelProviderError(
                f"Gemini API returned HTTP {exc.code}{suffix}: {detail}"
            ) from exc
        except (URLError, TimeoutError) as exc:
            if attempt < MAX_ATTEMPTS:
                _backoff(attempt)
                continue
            raise ModelProviderError(
                f"Could not reach Gemini API after {attempt} attempts: {exc}"
            ) from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ModelProviderError("Gemini returned an unreadable response.") from exc

    if result is None:
        raise ModelProviderError("Gemini request ended without a response.")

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
