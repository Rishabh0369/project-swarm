"""Deterministic multi-agent workflow used by the SWARM prototype.

This module deliberately does not pretend to generate or execute software.
It produces an inspectable planning/review trace until model and execution
providers are connected.
"""
from datetime import datetime, timezone
from uuid import uuid4


def _agent(name: str, role: str, output, mode: str = "simulation") -> dict:
    return {
        "agent": name,
        "role": role,
        "mode": mode,
        "output": output,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def run_swarm(brief: str, max_iterations: int = 2) -> dict:
    """Run the current deterministic planning workflow."""
    clean_brief = " ".join(brief.split())
    run_id = str(uuid4())
    created_at = datetime.now(timezone.utc).isoformat()

    plan = [
        "Extract the objective, target users, constraints, and success criteria.",
        "Separate essential features from optional enhancements.",
        "Propose a maintainable application architecture and component boundaries.",
        "Turn the requirements into an ordered implementation plan.",
        "Review risks, identify missing decisions, and define verification steps.",
    ]
    architecture = {
        "frontend": "HTML, CSS and JavaScript",
        "backend": "Python + FastAPI",
        "agent_execution": "Deterministic simulation; no model provider connected",
        "persistence": "Not implemented",
        "code_execution": "Not implemented",
    }
    agents = [
        _agent("Architect", "Converts the brief into a structured technical plan.", {
            "objective": clean_brief,
            "assumptions": ["The first release should prioritize a working vertical slice."],
            "plan": plan,
        }),
        _agent("Developer", "Defines implementation boundaries; does not write application code yet.", {
            "architecture": architecture,
            "implementation_order": [
                "Establish the application skeleton.",
                "Implement the highest-value user workflow.",
                "Add automated tests and error handling.",
                "Document setup and operational constraints.",
            ],
        }),
        _agent("Critic", "Challenges scope, assumptions, and delivery risks.", [
            {"risk": "The brief may omit measurable acceptance criteria.", "response": "Define observable outcomes before implementation."},
            {"risk": "A simulated workflow can be mistaken for real autonomous development.", "response": "Expose simulation mode clearly in every agent report."},
            {"risk": "Generated code is unsafe without isolation and validation.", "response": "Do not execute generated code until a sandbox exists."},
        ]),
    ]

    iterations = []
    for number in range(1, max_iterations + 1):
        iterations.append({
            "iteration": number,
            "changes": [
                "Rechecked scope against the stated objective.",
                "Made implementation steps more testable.",
                "Carried unresolved risks into the delivery checklist.",
            ],
        })

    agents.append(_agent("Optimizer", "Refines the plan using the review findings.", iterations))
    tests = [
        {"name": "Mission input accepted by workflow", "status": "PASS"},
        {"name": "All five agent roles represented", "status": "PASS"},
        {"name": "Requested iteration count respected", "status": "PASS"},
        {"name": "Real application generation", "status": "NOT IMPLEMENTED"},
        {"name": "Generated-code execution and runtime tests", "status": "NOT IMPLEMENTED"},
    ]
    agents.append(_agent("Tester", "Reports prototype workflow checks and current capability gaps.", tests))

    return {
        "run_id": run_id,
        "created_at": created_at,
        "status": "simulation_complete",
        "mode": "deterministic_simulation",
        "brief": clean_brief,
        "summary": "SWARM completed a simulated planning and review workflow. No application code was generated or executed.",
        "architecture": architecture,
        "plan": plan,
        "agents": agents,
        "iterations": iterations,
        "tests": tests,
        "next_steps": [
            "Connect a free-tier or local model provider through a configurable adapter.",
            "Persist missions, agent messages, and project artifacts.",
            "Implement real file-writing development with scoped workspace permissions.",
            "Add isolated code execution and automated test reporting.",
        ],
    }
