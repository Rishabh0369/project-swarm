# Project SWARM — v0.1

A browser-based prototype for a multi-agent software-building workflow.

## What works in v0.1
- Create a software project from a plain-language brief.
- A central controller runs a simulated Architect → Developer → Critic → Optimizer → Tester workflow.
- The dashboard shows each agent's contribution, the iteration history, and a final status.
- No API keys, paid services, or external AI calls are required.

## Important limitations
This is an orchestration prototype, not yet an autonomous production coding system.
The agents are deterministic simulations. The Developer creates a starter specification, not arbitrary executable application code. The Tester checks workflow completeness, not generated software in a sandbox.
Do not run untrusted generated code on your own machine. A restricted execution sandbox, real model adapters, persistence, and authentication are future milestones.

## Run locally
Requires Python 3.10+.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
uvicorn swarm.main:app --reload
```

Open http://127.0.0.1:8000

## Run in a cloud development environment
1. Upload this repository to GitHub.
2. Open it in a Python-capable cloud development environment.
3. Install dependencies with `pip install -r requirements.txt`.
4. Run `uvicorn swarm.main:app --host 0.0.0.0 --port 8000`.
5. Use the environment's forwarded-port preview.

## Project structure
```text
project-swarm/
├── swarm/
│   ├── __init__.py
│   ├── main.py
│   ├── orchestrator.py
│   └── static/
│       └── index.html
├── requirements.txt
├── .gitignore
└── README.md
```

## Next milestones
1. Save projects and runs in a database.
2. Add model-provider adapters (keys supplied by the owner; never commit keys).
3. Add a secure, resource-limited code execution sandbox.
4. Add real file generation, test execution, and downloadable project artifacts.
5. Add authentication before exposing the app to anyone else.
