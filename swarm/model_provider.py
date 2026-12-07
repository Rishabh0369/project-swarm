"""Minimal, dependency-free Gemini Interactions API adapter.

Credentials are read only from the server environment. Transient provider
failures receive bounded retries, followed by configured model fallbacks.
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
MAX_ATTEMPTS = 2
BASE_RETRY_DELAY_SECONDS = 0.25
MAX_RETRY_DELAY_SECONDS = 0.5
MODEL_REQUEST_TIMEOUT_SECONDS = 5
MODEL_TOTAL_TIMEOUT_SECONDS = 25
MODEL_PER_MODEL_TIMEOUT_SECONDS = 6
DEFAULT_MODEL = "gemini-3.5-flash-lite"
# A distinct lightweight serving tier gives the fallback chain another route
# when the regular Flash models are temporarily capacity-constrained.
DEFAULT_FALLBACK_MODELS = ("gemini-3.6-flash", "gemini-3.8-flash", "gemini-3.1-flash-lite")


class ModelProviderError(RuntimeError):
    """Raised when a configured model provider cannot complete a request."""


class _TransientModelProviderError(ModelProviderError):
    """Internal signal that another configured model may be attempted."""


class _QuotaExhaustedError(_TransientModelProviderError):
    """A provider quota is exhausted; retrying the same model is wasteful."""


def _is_quota_exhausted(detail: str) -> bool:
    text = detail.lower()
    return "resource_exhausted" in text or "quota" in text or "daily limit" in text


def _configured_models():
    primary = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    raw_fallbacks = os.getenv(
        "GEMINI_FALLBACK_MODELS", ",".join(DEFAULT_FALLBACK_MODELS)
    )
    fallbacks = []
    for item in raw_fallbacks.split(","):
        model = item.strip()
        if model and model != primary and model not in fallbacks:
            fallbacks.append(model)
    return primary, fallbacks


def is_configured() -> bool:
    selected = os.getenv("MODEL_PROVIDER", "gemini").strip().lower()
    return bool(os.getenv("OPENAI_API_KEY")) if selected == "openai" else bool(os.getenv("GEMINI_API_KEY"))


def provider_status() -> dict:
    primary, fallbacks = _configured_models()
    selected = os.getenv("MODEL_PROVIDER", "gemini").strip().lower()
    configured = is_configured()
    model = os.getenv("OPENAI_MODEL", "gpt-6.2-sol") if selected == "openai" else primary
    return {
        "provider": selected if configured else None,
        "configured": configured,
        "model": model if configured else None,
        "fallback_provider": "gemini" if selected == "openai" and os.getenv("GEMINI_API_KEY") else None,
        "fallback_models": fallbacks if configured and selected == "gemini" else [],
        "availability": "unknown" if configured else "not_configured",
        "mode": "configured_unverified" if configured else "planning_only",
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


def _backoff(attempt: int, retry_after=None, remaining=None):
    if retry_after is not None:
        delay = retry_after
    else:
        delay = min(BASE_RETRY_DELAY_SECONDS * (2 ** (attempt - 1)), MAX_RETRY_DELAY_SECONDS)
        delay = random.uniform(delay * 0.75, delay * 1.25)
    delay = min(delay, MAX_RETRY_DELAY_SECONDS)
    if remaining is not None:
        delay = min(delay, max(0.0, remaining))
    if delay > 0:
        time.sleep(delay)


def _request_model(prompt: str, api_key: str, model: str, deadline: float):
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

    for attempt in range(1, MAX_ATTEMPTS + 1):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise _TransientModelProviderError(
                f"Gemini request deadline reached before {model} could respond."
            )
        try:
            with urlopen(request, timeout=min(MODEL_REQUEST_TIMEOUT_SECONDS, remaining)) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:1200]
            message = f"Gemini model {model} returned HTTP {exc.code}"
            if exc.code == 429 and _is_quota_exhausted(detail):
                raise _QuotaExhaustedError(f"{message}: {detail}") from exc
            if exc.code in RETRYABLE_HTTP_STATUS:
                if attempt < MAX_ATTEMPTS:
                    _backoff(attempt, _retry_after_seconds(exc), deadline - time.monotonic())
                    continue
                raise _TransientModelProviderError(
                    f"{message} after {attempt} attempts: {detail}"
                ) from exc
            suffix = f" after {attempt} attempts" if attempt > 1 else ""
            raise ModelProviderError(f"{message}{suffix}: {detail}") from exc
        except (URLError, TimeoutError) as exc:
            if attempt < MAX_ATTEMPTS:
                _backoff(attempt, remaining=deadline - time.monotonic())
                continue
            raise _TransientModelProviderError(
                f"Could not reach Gemini model {model} after {attempt} attempts: {exc}"
            ) from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ModelProviderError(
                f"Gemini model {model} returned an unreadable response."
            ) from exc



def _request_generate_content(prompt: str, api_key: str, model: str, deadline: float):
    """Fallback transport using Gemini's standard generateContent REST API."""
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise _TransientModelProviderError(
            f"generateContent fallback deadline reached before {model} could respond."
        )
    payload = json.dumps({
        "contents": [{"role": "user", "parts": [{"text": prompt}]}]
    }).encode("utf-8")
    request = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=min(MODEL_REQUEST_TIMEOUT_SECONDS, remaining)) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:1000]
        message = f"Gemini generateContent for {model} returned HTTP {exc.code}: {detail}"
        if exc.code == 429 and _is_quota_exhausted(detail):
            raise _QuotaExhaustedError(message) from exc
        if exc.code in RETRYABLE_HTTP_STATUS:
            raise _TransientModelProviderError(message) from exc
        raise ModelProviderError(message) from exc
    except (URLError, TimeoutError) as exc:
        raise _TransientModelProviderError(
            f"Gemini generateContent for {model} could not complete: {exc}"
        ) from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ModelProviderError(
            f"Gemini generateContent for {model} returned unreadable JSON."
        ) from exc

    candidates = result.get("candidates") or []
    for candidate in candidates:
        content = candidate.get("content") or {}
        for part in content.get("parts") or []:
            if part.get("text"):
                return part["text"].strip()
    prompt_feedback = result.get("promptFeedback") or {}
    block_reason = prompt_feedback.get("blockReason")
    if block_reason:
        raise ModelProviderError(
            f"Gemini generateContent for {model} blocked the prompt: {block_reason}."
        )
    raise ModelProviderError(
        f"Gemini generateContent for {model} returned no text candidate."
    )


def _extract_text(result: dict, model: str) -> str:
    if result.get("status") == "failed":
        raise ModelProviderError(
            f"Gemini interaction failed on {model}: "
            + json.dumps(result.get("errors", []))[:1000]
        )

    chunks = []
    for step in result.get("steps", []):
        if step.get("type") == "model_output":
            for part in step.get("content", []):
                if part.get("type") == "text" and part.get("text"):
                    chunks.append(part["text"])
    output = result.get("output_text") or "\n".join(chunks)
    if not output.strip():
        raise ModelProviderError(f"Gemini model {model} returned no text output.")
    return output.strip()


def _generate_gemini_text(prompt: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ModelProviderError(
            "Gemini is not configured. Set GEMINI_API_KEY in the server environment."
        )

    primary, fallbacks = _configured_models()
    models = [primary, *fallbacks]
    failures = []
    deadline = time.monotonic() + MODEL_TOTAL_TIMEOUT_SECONDS
    for index, model in enumerate(models):
        if time.monotonic() >= deadline:
            failures.append(f"Global Gemini request deadline ({MODEL_TOTAL_TIMEOUT_SECONDS}s) reached.")
            break
        try:
            model_deadline = min(deadline, time.monotonic() + MODEL_PER_MODEL_TIMEOUT_SECONDS)
            result = _request_model(prompt, api_key, model, model_deadline)
            return _extract_text(result, model)
        except _TransientModelProviderError as exc:
            failures.append(str(exc))
            # A quota-exhausted model cannot recover by switching API
            # transports. Skip it immediately and try the next configured model.
            if not isinstance(exc, _QuotaExhaustedError):
                # A separate REST transport can recover when the Interactions
                # endpoint is degraded while the model itself remains available.
                try:
                    fallback_text = _request_generate_content(
                        prompt, api_key, model, deadline
                    )
                    if fallback_text:
                        return fallback_text
                except _TransientModelProviderError as transport_exc:
                    failures.append(str(transport_exc))
            if index == len(models) - 1:
                break
            continue

    tried = ", ".join(models)
    details = " | ".join(failures)
    raise ModelProviderError(
        f"All configured Gemini models failed transiently ({tried}). {details}"
    )

def generate_text(prompt: str) -> str:
    selected = os.getenv("MODEL_PROVIDER", "gemini").strip().lower()
    if selected == "openai":
        from .openai_provider import generate_text as openai_generate
        from .openai_provider import OpenAIProviderError, TransientOpenAIError
        try:
            return openai_generate(prompt)
        except TransientOpenAIError as exc:
            if os.getenv("GEMINI_API_KEY"):
                try:
                    return _generate_gemini_text(prompt)
                except ModelProviderError as fallback_exc:
                    raise ModelProviderError("OpenAI failed and Gemini fallback failed: " + str(fallback_exc)) from fallback_exc
            raise ModelProviderError("OpenAI failed and Gemini fallback is not configured: " + str(exc)) from exc
        except OpenAIProviderError as exc:
            raise ModelProviderError(str(exc)) from exc
    if selected != "gemini":
        raise ModelProviderError("Unsupported MODEL_PROVIDER. Use 'gemini' or 'openai'.")
    return _generate_gemini_text(prompt)
