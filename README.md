# Project SWARM

SWARM is an early-stage multi-agent software-development system. The current release is a **deterministic workflow prototype**: it creates an inspectable planning, critique, optimization, and testing trace. It does not yet call an AI model, generate application code, execute code, or persist missions.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn swarm.main:app --host 0.0.0.0 --port 8000
```

Open http://localhost:8000. The API provides:

- `GET /api/health` — service status and version.
- `POST /api/run` — run a simulated mission.

Example request:

```json
{
  "brief": "Build a personal task manager with projects, due dates, and a mobile-friendly interface.",
  "max_iterations": 2
}
```

The brief must contain 10–3,000 characters. `max_iterations` must be between 1 and 3.

## Deployment

The repository includes a root `main.py` compatibility entrypoint for platforms configured with `uvicorn main:app`. The package entrypoint is `uvicorn swarm.main:app`.

## Current capabilities and limitations

- Five specialist roles are represented: Architect, Developer, Critic, Optimizer, and Tester.
- Agent reports and review rounds are deterministic placeholders, not independent model calls.
- Workflow checks describe prototype-level checks; they are not tests of generated applications.
- No external model API key or paid service is required for this prototype.
- Persistent storage, real model orchestration, code generation, sandboxed execution, and end-to-end application tests remain future work.

## Development direction

Build a real vertical slice in stages: configurable model adapter, persistent mission state, scoped workspace/file operations, isolated execution, and a test–review–repair loop. Keep simulation and real execution modes explicitly distinguishable.
