# Project SWARM v0.1

A browser-based prototype demonstrating a multi-agent software-planning workflow.

## Run locally or in a cloud development environment

```bash
pip install -r requirements.txt
uvicorn swarm.main:app --host 0.0.0.0 --port 8000
```

Open the forwarded port 8000 URL provided by your development environment.

## Current limitations

This version uses deterministic mock agents. It does not call external AI models, generate complete applications, execute generated code, or persist run history. Those capabilities will be added in later stages.
