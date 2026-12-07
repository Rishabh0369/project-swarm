# Project SWARM

SWARM is a multi-agent software-development prototype. It accepts a software mission, creates a structured plan, proposes source files through a model-backed Developer, reviews those files with static safety checks, and verifies selected file formats without executing generated code.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements-dev.txt
uvicorn swarm.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`.

## Configure Gemini

1. Create a Gemini API key using Google AI Studio.
2. Set `GEMINI_API_KEY` as a server environment variable. Never put it in source code or the browser.
3. Optionally set `GEMINI_MODEL`; the default is `gemini-3.5-flash-lite`.
4. Optionally set `GEMINI_FALLBACK_MODELS` to a comma-separated list. Defaults: `gemini-3.6-flash,gemini-3.8-flash,gemini-3.1-flash-lite`.
5. Check `GET /api/providers` after deployment.

The service is designed to stay on free tiers. API quotas and availability depend on the provider. Do not enable billing or a paid tier without an explicit decision. Transient Gemini errors use bounded retries and model fallbacks; if all fail, SWARM clearly returns an offline planning simulation instead of pretending that code was generated.

## Mission workflow

- **Architect:** model-backed structured specification and implementation plan.
- **Developer:** model-backed proposal of 1–5 bounded source files.
- **Critic:** non-executing static review for Python syntax issues, selected risky imports/calls, and likely hard-coded credentials.
- **Workspace:** Critic-approved files are written to a bounded project folder and downloadable ZIP. Paths, file counts, and content sizes are validated.
- **Tester:** performs non-executing checks for Python syntax, JSON validity, HTML tokenization, and ZIP integrity. Unsupported file types are explicitly marked NOT RUN.
- **Optimizer:** runs a bounded Critic-driven repair loop. When static review finds issues, it sends the complete current proposal and findings back to the Developer for a replacement proposal, then reviews again. Each recorded round corresponds to a real review; planning-only fallback creates no fake iterations.

Generated code is never imported or executed by the web service. The current Tester is not a substitute for application runtime tests, browser tests, or security testing. The Critic is a lightweight static reviewer, not a complete security audit.

## Storage and execution limits

The workspace currently uses the service filesystem under `/tmp/swarm-workspaces` by default. On free Render instances this storage is ephemeral and may be lost after restart or redeploy. Do not treat it as durable project storage.

An isolated execution sandbox and actual application runtime tests are not implemented yet. The dashboard now keeps up to 20 completed mission results in browser-local storage on the device used to access it, and provides JSON export for one mission or the full archive. This archive survives server restarts and redeploys, but it is not synchronized across devices and can be cleared with browser data; export the JSON archive for an independent backup. Server-side job state and generated ZIP workspaces remain ephemeral on the free Render service. The repair loop is model-backed and only runs when the provider responds; it does not execute generated code. These are explicit engineering boundaries, not completed features.

## API

- `GET /` — command centre.
- `GET /api/health` — service and provider status; never returns credentials.
- `GET /api/providers` — configured provider and model status.
- `POST /api/run` — synchronous mission endpoint for direct API clients.
- `POST /api/runs` — queue a mission and return a job ID immediately.
- `GET /api/runs/{job_id}` — poll a background mission until it completes or fails. The in-memory queue is per service process and is not durable across restarts or deploys.
- Both mission endpoints accept a 10–3,000 character brief and 1–3 actual Critic review rounds.
- `GET /api/workspaces/{run_id}/download` — download an approved project ZIP.

The command centre's **Saved mission archive** stores up to 20 completed results locally in the browser. Use **Export all missions** to save a portable JSON backup; individual mission results can also be restored from the archive list.

Example request:

```json
{
  "brief": "Build a personal task manager with projects, due dates, and a mobile-friendly interface.",
  "max_iterations": 2
}
```

## Automated tests

Run the offline suite:

```bash
python -m unittest discover -s tests -v
```

GitHub Actions runs the suite on pushes and pull requests. Tests mock provider calls and do not consume model API credits.

## Optional OpenAI provider

OpenAI can be selected with `MODEL_PROVIDER=openai` and `OPENAI_API_KEY`. Optionally set `OPENAI_MODEL`. API usage is billed separately from ChatGPT subscriptions. Do not activate it unless possible API charges have been explicitly approved.
