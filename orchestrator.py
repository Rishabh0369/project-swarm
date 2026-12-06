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
    """Run a deterministic mock-agent workflow; no external model calls."""
    clean_brief = " ".join(brief.split())
    plan = [
        "Define the user and problem.",
        "Prioritize the minimum viable feature set.",
        "Choose a simple architecture.",
        "Implement one complete user journey.",
        "Test and document limitations.",
    ]
    architecture = {
        "interface": "Browser-based web application",
        "backend": "Python + FastAPI",
        "state": "In-memory prototype",
        "model_strategy": "Mock agents; provider adapters planned",
        "execution_policy": "No generated code execution",
    }
    critique = [
        {"severity": "medium", "finding": "The brief may be too broad.",
         "recommendation": "Start with one end-to-end user journey."},
        {"severity": "medium", "finding": "Mock agents are not real model reasoning.",
         "recommendation": "Add provider adapters as a separate milestone."},
        {"severity": "low", "finding": "Runs are not persisted.",
         "recommendation": "Add a database after validating the workflow."},
    ]
    iterations = []
    score = 60
    for n in range(1, max_iterations + 1):
        score = min(90, score + 10)
        iterations.append({
            "iteration": n,
            "quality_score": score,
            "changes": [
                "Narrow the first release to one complete user journey.",
                "Keep model integration and code execution separate.",
                "Make limitations explicit and testable.",
            ],
        })
    tests = [
        {"name": "Brief validation", "status": "PASS"},
        {"name": "Agent workflow completed", "status": "PASS"},
        {"name": "Iteration limit respected", "status": "PASS"},
        {"name": "Generated code executed", "status": "NOT RUN",
         "note": "Code execution is not implemented in v0.1."},
    ]
    agents = [
        _agent("Architect", "Plans the solution.",
               {"understanding": clean_brief, "plan": plan, "architecture": architecture}),
        _agent("Developer", "Defines implementation tasks.",
               {"deliverables": ["Browser interface", "Backend API", "Input validation"],
                "note": "This is a workflow demo, not yet an automatic app builder."}),
        _agent("Critic", "Challenges assumptions.", critique),
        _agent("Optimizer", "Applies improvements.", iterations[-1]["changes"]),
        _agent("Tester", "Checks the prototype workflow.", tests),
    ]
    return {
        "run_id": str(uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "prototype_complete",
        "brief": clean_brief,
        "quality_score": score,
        "summary": "SWARM completed its simulated planning, criticism, optimization, and checks.",
        "architecture": architecture,
        "plan": plan,
        "agents": agents,
        "iterations": iterations,
        "tests": tests,
        "next_steps": [
            "Add persistent project and run storage.",
            "Connect real AI model providers through server-side adapters.",
            "Implement an isolated, resource-limited execution sandbox.",
        ],
    }
