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
    run_id = str(uuid4())
    clean_brief = " ".join(brief.split())

    plan = [
        "Understand the user's requirements.",
        "Identify essential features.",
        "Design the software architecture.",
        "Create an implementation plan.",
        "Test and evaluate the result.",
    ]

    architecture = {
        "frontend": "HTML, CSS and JavaScript",
        "backend": "Python + FastAPI",
        "agents": "Simulated agents for prototype",
        "database": "Planned for future version",
    }

    agents = [
        _agent("Architect", "Designs the system.",
               {"brief": clean_brief, "plan": plan}),
        _agent("Developer", "Plans implementation.",
               {"architecture": architecture}),
        _agent("Critic", "Identifies weaknesses.", [
            "Keep the first version focused.",
            "Add real AI providers in a later milestone.",
            "Test all generated software before delivery.",
        ]),
    ]

    iterations = []
    score = 60

    for number in range(1, max_iterations + 1):
        score = min(90, score + 10)
        iterations.append({
            "iteration": number,
            "quality_score": score,
            "changes": [
                "Improve clarity.",
                "Review architecture.",
                "Prioritize testability.",
            ],
        })

    agents.append(_agent(
        "Optimizer",
        "Improves the proposed solution.",
        iterations,
    ))

    tests = [
        {"name": "Input validation", "status": "PASS"},
        {"name": "Agent workflow", "status": "PASS"},
        {"name": "Iteration limit", "status": "PASS"},
        {"name": "Real application generation", "status": "NOT IMPLEMENTED"},
    ]

    agents.append(_agent("Tester", "Checks the workflow.", tests))

    return {
        "run_id": run_id,
        "status": "prototype_complete",
        "brief": clean_brief,
        "quality_score": score,
        "summary": "SWARM completed its simulated agent workflow.",
        "architecture": architecture,
        "plan": plan,
        "agents": agents,
        "iterations": iterations,
        "tests": tests,
        "next_steps": [
            "Add persistent storage.",
            "Integrate real AI models.",
            "Build a secure code execution environment.",
        ],
    }
