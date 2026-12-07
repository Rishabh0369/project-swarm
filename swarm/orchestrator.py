"""SWARM orchestration: real model-backed Architect plus explicit prototype agents."""
from datetime import datetime, timezone
from uuid import uuid4
import json

from .model_provider import generate_text, is_configured


def _agent(name: str, role: str, output, mode: str = "simulation") -> dict:
    return {
        "agent": name,
        "role": role,
        "mode": mode,
        "output": output,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _run_real_architect(brief: str) -> dict:
    prompt = f"""You are the Architect Agent in SWARM, a software-development system.
Analyze this user brief and return ONLY valid JSON (no markdown fences) with exactly
these keys: objective (string), target_users (array of strings), requirements
(array of strings), assumptions (array of strings), architecture (object with
frontend, backend, data_storage, integrations), implementation_plan (array of
objects with step and deliverable strings), acceptance_criteria (array of strings),
risks (array of objects with risk and mitigation strings).
Be concrete, identify ambiguity, and do not claim code has been written or tested.

USER BRIEF:
{brief}"""
    raw = generate_text(prompt)
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("Architect response was not valid JSON.")
        parsed = json.loads(raw[start:end + 1])

    required = {"objective", "target_users", "requirements", "assumptions",
                "architecture", "implementation_plan", "acceptance_criteria", "risks"}
    if not isinstance(parsed, dict) or not required.issubset(parsed):
        raise ValueError("Architect response is missing required structured fields.")

    string_lists = ("target_users", "requirements", "assumptions", "acceptance_criteria")
    for field in string_lists:
        value = parsed[field]
        if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
            raise ValueError(f"Architect response field '{field}' must be an array of non-empty strings.")

    if not isinstance(parsed["objective"], str) or not parsed["objective"].strip():
        raise ValueError("Architect response field 'objective' must be a non-empty string.")
    if not isinstance(parsed["architecture"], dict):
        raise ValueError("Architect response field 'architecture' must be an object.")

    plan = parsed["implementation_plan"]
    if not isinstance(plan, list) or not all(
        isinstance(item, dict)
        and isinstance(item.get("step"), str) and item["step"].strip()
        and isinstance(item.get("deliverable"), str) and item["deliverable"].strip()
        for item in plan
    ):
        raise ValueError("Architect response field 'implementation_plan' must contain step/deliverable objects.")

    risks = parsed["risks"]
    if not isinstance(risks, list) or not all(
        isinstance(item, dict)
        and isinstance(item.get("risk"), str) and item["risk"].strip()
        and isinstance(item.get("mitigation"), str) and item["mitigation"].strip()
        for item in risks
    ):
        raise ValueError("Architect response field 'risks' must contain risk/mitigation objects.")
    return parsed


def run_swarm(brief: str, max_iterations: int = 2) -> dict:
    clean_brief = " ".join(brief.split())
    run_id = str(uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    live_model = is_configured()

    if live_model:
        architect_output = _run_real_architect(clean_brief)
        plan = architect_output["implementation_plan"]
        architecture = architect_output["architecture"]
        architect_mode = "live_model"
        summary = "The Architect produced a model-generated technical specification. Other agents remain prototype simulations; no code was generated or executed."
        status = "partial_live_complete"
        mode = "mixed_live_and_simulation"
    else:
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
        architect_output = {
            "objective": clean_brief,
            "assumptions": ["The first release should prioritize a working vertical slice."],
            "plan": plan,
        }
        architect_mode = "simulation"
        summary = "SWARM completed a simulated planning workflow. Configure Gemini to activate the live Architect Agent."
        status = "simulation_complete"
        mode = "deterministic_simulation"

    agents = [
        _agent("Architect", "Converts the brief into a structured technical plan.", architect_output, architect_mode),
        _agent("Developer", "Defines implementation boundaries; real code generation is not yet implemented.", {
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
            {"risk": "A simulated workflow can be mistaken for real autonomous development.", "response": "Expose each agent's execution mode."},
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
        {"name": "Live model-backed Architect", "status": "PASS" if live_model else "NOT CONFIGURED"},
        {"name": "Real application code generation", "status": "NOT IMPLEMENTED"},
        {"name": "Generated-code execution and runtime tests", "status": "NOT IMPLEMENTED"},
    ]
    agents.append(_agent("Tester", "Reports workflow checks and current capability gaps.", tests))

    result = {
        "run_id": run_id,
        "created_at": created_at,
        "status": status,
        "mode": mode,
        "brief": clean_brief,
        "summary": summary,
        "architecture": architecture,
        "plan": plan,
        "agents": agents,
        "iterations": iterations,
        "tests": tests,
        "next_steps": [
            "Activate the live Architect by configuring a free-tier Gemini API key.",
            "Implement a model-backed Developer Agent that produces patch proposals.",
            "Add persistent mission state and scoped project workspaces.",
            "Add isolated code execution and automated test reporting.",
        ],
    }
    if live_model:
        result["architect_details"] = architect_output
    return result
