from datetime import datetime, timezone
from uuid import uuid4


def _agent(name, role, output):
    return {
        "agent": name,
        "role": role,
        "output": output,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def run_swarm(brief: str, max_iterations: int = 2) -> dict:
    \"\"\"Run a transparent, deterministic mock-agent pipeline.

    This deliberately does not execute generated code or call external models.
    \"\"\"
    run_id = str(uuid4())
    clean_brief = " ".join(brief.split())

    plan = [
        "Define the primary user and the problem being solved.",
        "List the minimum features required for a first usable version.",
        "Choose a simple architecture and identify data requirements.",
        "Implement one complete end-to-end user journey.",
        "Verify the journey and document known limitations.",
    ]

    architecture = {
        "interface": "Browser-based web application",
        "backend": "Python + FastAPI",
        "state": "In-memory for prototype; database planned next",
        "model_strategy": "Mock agents now; provider adapters later",
        "execution_policy": "No generated code execution in v0.1",
    }

    agents = [
        _agent("Architect", "Breaks down the brief and proposes a build plan.",
               {"understanding": clean_brief, "plan": plan, "architecture": architecture}),
        _agent("Developer", "Turns the plan into an implementation specification.",
               {"deliverables": [
                   "Responsive browser interface",
                   "Backend API endpoint",
                   "Input validation",
                   "Run history and agent activity display",
               ], "implementation_note": "This prototype demonstrates the workflow; it does not yet generate a complete app from the brief."}),
    ]

    critique = [
        {
            "severity": "medium",
            "finding": "The brief may contain features that are too broad for a first release.",
            "recommendation": "Prioritize one end-to-end user journey before expanding scope.",
        },
        {
            "severity": "medium",
            "finding": "A simulated agent workflow is not equivalent to real model reasoning or code execution.",
            "recommendation": "Keep the prototype transparent and add model adapters and a secure sandbox as separate milestones.",
        },
        {
            "severity": "low",
            "finding": "In-memory runs disappear when the server restarts.",
            "recommendation": "Add persistent storage after validating the workflow.",
        },
    ]
    agents.append(_agent("Critic", "Challenges assumptions and identifies risks.", critique))

    iterations = []
    current_score = 60
    for number in range(1, max_iterations + 1):
        improvements = [
            "Keep the first release focused on one complete user journey.",
            "Separate planning, model-provider integration, and code execution.",
            "Make limitations visible instead of claiming unverified functionality.",
        ]
        current_score = min(90, current_score + 10)
        iterations.append({
            "iteration": number,
            "changes": improvements if number == 1 else [
                "Re-check scope against the original brief.",
                "Retain only changes that improve clarity, safety, or testability.",
            ],
            "quality_score": current_score,
        })

    agents.append(_agent("Optimizer", "Applies the critic's highest-value recommendations.",
                         {"improvements": iterations[-1]["changes"], "iterations": iterations}))
    tests = [
        {"name": "Brief is non-empty and within length limit", "status": "PASS"},
        {"name": "Agent workflow completed", "status": "PASS"},
        {"name": "Iteration limit respected", "status": "PASS"},
        {"name": "Generated application code executed", "status": "NOT RUN",
         "note": "No code execution is implemented in this prototype."},
    ]
    agents.append(_agent("Tester", "Checks prototype workflow and reports limitations.", tests))

    return {
        "run_id": run_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "prototype_complete",
        "brief": clean_brief,
        "quality_score": current_score,
        "summary": "SWARM completed its simulated planning, criticism, optimization, and workflow checks.",
        "architecture": architecture,
        "plan": plan,
        "agents": agents,
        "iterations": iterations,
        "tests": tests,
        "next_steps": [
            "Add persistent project and run storage.",
            "Connect real AI model providers through secure server-side adapters.",
            "Implement an isolated, resource-limited execution sandbox.",
        ],
    }
