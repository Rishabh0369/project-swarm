# Project SWARM

SWARM is an early-stage multi-agent software-development system. Version 0.2 adds a configurable, model-backed Architect Agent using the Gemini Interactions API. Until a provider key is configured, SWARM safely remains in deterministic simulation mode.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn swarm.main:app --host 0.0.0.0 --port 8000
```

## Configure the live Architect (optional, free-tier key)

1. Create a Gemini API key in Google AI Studio.
2. Set `GEMINI_API_KEY` as a server environment variable. Never put it in source code or the browser.
3. Optionally set `GEMINI_MODEL` to choose the primary supported model. The default is `gemini-3.8-flash`.
4. Optionally set `GEMINI_FALLBACK_MODELS` to a comma-separated list of fallback model IDs. The default fallback is `gemini-3.6-flash`; set it to an empty value to disable fallback.
5. Restart the service and check `GET /api/providers`.

The adapter uses Google's REST Interactions API and Python's standard library; no additional package is required. Free-tier availability, quotas, and supported models depend on Google's current account and region policies. Do not enable billing or a paid tier for this project.

### Transient API failure handling and fallback

Gemini HTTP 429, 500, 502, 503, and 504 responses, plus network timeouts/connection failures, are retried up to three total attempts per model with exponential backoff and jitter. A valid `Retry-After` header is respected (bounded to eight seconds). After the primary model exhausts its retry budget on a transient failure, SWARM tries each configured fallback model in order, with the same bounded retry policy. Authentication, permission, invalid-request, and other non-transient errors fail immediately and do not trigger fallback. This improves resilience but cannot guarantee recovery when Google's service or account quota is unavailable.

The default fallback `gemini-3.6-flash` is listed by Google's current model/pricing documentation as a free-tier model and is shown in Interactions API model guidance. Model access and quotas remain account-dependent.

Run the offline provider tests with:

```bash
python -m unittest discover -s tests -v
```

## API

- `GET /api/health` — service and provider status (never exposes credentials).
- `GET /api/providers` — reports whether the model provider is configured.
- `POST /api/run` — run a mission with a 10–3,000 character brief and 1–3 iterations.

Example:

```json
{
  "brief": "Build a personal task manager with projects, due dates, and a mobile-friendly interface.",
  "max_iterations": 2
}
```

## Current capability boundaries

- The Architect can produce a real model-generated technical specification when Gemini is configured.
- Developer, Critic, Optimizer, and Tester are still deterministic prototype agents.
- No application code is written, executed, or tested yet.
- No mission persistence or sandbox exists.
- Each agent response reports its mode so simulation is not presented as real model work.

## Next engineering milestones

1. Model-backed Developer Agent with structured patch proposals.
2. Persistent mission and agent-message storage.
3. Scoped workspace and safe file operations.
4. Isolated execution, automated tests, and review/repair loops.
