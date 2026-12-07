"""Small OpenAI Responses API adapter; credentials stay server-side."""
import json, os, time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
RETRYABLE = {429, 500, 502, 503, 504}
class OpenAIProviderError(RuntimeError): pass
class TransientOpenAIError(OpenAIProviderError): pass

def generate_text(prompt: str) -> str:
    key = os.getenv("OPENAI_API_KEY")
    if not key: raise OpenAIProviderError("OPENAI_API_KEY is not configured.")
    model = os.getenv("OPENAI_MODEL", "gpt-6.2-sol").strip() or "gpt-6.2-sol"
    body = json.dumps({"model": model, "input": prompt, "store": False, "max_output_tokens": 1600}).encode("utf-8")
    request = Request("https://api.openai.com/v1/responses", data=body, headers={"Content-Type":"application/json","Authorization":"Bearer "+key}, method="POST")
    deadline = time.monotonic() + 24
    for attempt in range(2):
        remaining = deadline - time.monotonic()
        if remaining <= 0: raise TransientOpenAIError("OpenAI request exceeded its 24-second budget.")
        try:
            with urlopen(request, timeout=min(12, remaining)) as response: data = json.loads(response.read().decode("utf-8"))
            output = data.get("output_text")
            if not output:
                chunks = []
                for item in data.get("output", []):
                    if item.get("type") == "message":
                        chunks.extend(part.get("text","") for part in item.get("content",[]) if part.get("type")=="output_text")
                output = "\n".join(chunks)
            if not output or not output.strip(): raise OpenAIProviderError("OpenAI returned no text output.")
            return output.strip()
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:1000]
            message = "OpenAI returned HTTP " + str(exc.code) + ": " + detail
            if exc.code not in RETRYABLE or attempt == 1:
                if exc.code in RETRYABLE: raise TransientOpenAIError(message) from exc
                raise OpenAIProviderError(message) from exc
            time.sleep(0.5)
        except (URLError, TimeoutError) as exc:
            if attempt == 1: raise TransientOpenAIError("OpenAI connection failed: " + str(exc)) from exc
            time.sleep(0.5)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise OpenAIProviderError("OpenAI returned an unreadable response.") from exc
    raise TransientOpenAIError("OpenAI request failed.")
