# Project SWARM

SWARM is an early-stage multi-agent software-development system. It accepts a software mission, asks a model-backed Architect to produce a structured specification, asks a model-backed Developer to propose source files, and runs a non-executing Critic review over the proposal.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn swarm.main:app --host 0.0.0.0 --port 8000
```

## Configure Gemini (default provider)

1. Create a Gemini API key using Google AI Studio.
2. Set `GEMINI_API_KEY` as a server environment variable. Never put it in source code or the browser.
3. Optionally set `GEMINI_MODEL` for the primary model. The default is `gemini-3.8-flash`.
4. Optionally set `GEMINI_FALLBACK_MODELS` to a comma-separated list. Defaults: `gemini-3.6-flash,gemini-3.5-flash-lite`.
5. Check `GET /api/providers` after deployment.

The Gemini adapter uses the REST Interactions API and Python's standard library. Availability, quotas, and model access depend on Google's service and the user's account/region. The project is designed to stay on free tiers; do not enable billing or a paid tier without an explicit decision.

### Failure and latency bounds

Transient HTTP 429, 500, 502, 503, and 504 responses and network timeouts receive up to two attempts per model. SWARM then tries configured fallback models. Each request has an 8-second per-attempt timeout and a 20-second overall Gemini generation deadline, including retries and fallback attempts. Retry delays are bounded. Authentication, permission, invalid-request, and other non-transient errors fail immediately. These controls limit waiting time but cannot guarantee provider availability.

## API

- `GET /api/health` — service and provider status; never returns credentials.
- `GET /api/providers` — configured provider and model status.
- `POST /api/run` — run a mission with a 10–3,000 character brief and 1–3 requested review rounds.

Example request:

```json
{
  "brief": "Build a personal task manager with projects, due dates, and a mobile-friendly interface.",
  "max_iterations": 2
}
```

## Current capability boundaries

- **Architect — live model:** produces a structured technical specification.
- **Developer — live model:** proposes 1–5 complete source files with bounded file sizes and relative paths.
- **Critic — static review:** checks Python syntax, selected risky execution patterns, and likely hard-coded credentials. It does not import or execute generated files.
- **Optimizer — prototype:** records deterministic planning refinements; it is not yet model-backed.
- **Tester — prototype:** reports workflow and capability checks; it does not run generated application tests.

When a Developer proposal is returned, the command centre displays the proposed files and provides individual downloads. The files are proposals only: SWARM does not yet write them into a persistent project workspace, execute them, or run their application tests. A Critic finding changes the mission status to `code_proposal_needs_review`; a clean static review produces `code_proposal_ready`.

No mission database, persistent workspace, or isolated execution sandbox exists yet. The service's free hosting filesystem must not be treated as durable storage.

## Automated tests

Install development dependencies and run the offline suite:

```bash
pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

GitHub Actions runs the same suite on pushes and pull requests to `main`. Tests mock model-provider calls and do not consume Gemini or OpenAI API credits.

## Optional OpenAI provider

Gemini remains the default. OpenAI can be selected with `MODEL_PROVIDER=openai` and `OPENAI_API_KEY`. Optionally set `OPENAI_MODEL`. OpenAI API usage is billed separately from ChatGPT subscriptions. Do not activate it unless you have explicitly approved possible API charges. Keep all keys in server-side environment variables; never commit them or expose them to the browser.
