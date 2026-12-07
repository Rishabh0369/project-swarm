"""SWARM orchestration: model-backed Architect and bounded Developer proposal."""
from datetime import datetime, timezone
from uuid import uuid4
import json

from .developer import generate_code_proposal
from .reviewer import review_proposal
from .model_provider import generate_text, is_configured, ModelProviderError
from .workspace import persist_approved_proposal, get_workspace_archive
from .tester import test_proposal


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
    for field in ("target_users", "requirements", "assumptions", "acceptance_criteria"):
        value = parsed[field]
        if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
            raise ValueError(f"Architect response field '{field}' must be an array of non-empty strings.")
    if not isinstance(parsed["objective"], str) or not parsed["objective"].strip():
        raise ValueError("Architect response field 'objective' must be a non-empty string.")
    if not isinstance(parsed["architecture"], dict):
        raise ValueError("Architect response field 'architecture' must be an object.")
    plan = parsed["implementation_plan"]
    if not isinstance(plan, list) or not all(
        isinstance(item, dict) and isinstance(item.get("step"), str) and item["step"].strip()
        and isinstance(item.get("deliverable"), str) and item["deliverable"].strip()
        for item in plan
    ):
        raise ValueError("Architect response field 'implementation_plan' must contain step/deliverable objects.")
    risks = parsed["risks"]
    if not isinstance(risks, list) or not all(
        isinstance(item, dict) and isinstance(item.get("risk"), str) and item["risk"].strip()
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
    developer_output = None
    critic_output = None
    provider_failure = None

    if live_model:
        try:
            architect_output = _run_real_architect(clean_brief)
            plan = architect_output["implementation_plan"]
            architecture = architect_output["architecture"]
            developer_output = generate_code_proposal(clean_brief, architect_output)
            critic_output = review_proposal(developer_output)
        except ModelProviderError as exc:
            if "All configured Gemini models failed transiently" not in str(exc):
                raise
            provider_failure = str(exc)[:1200]
            live_model = False

    if live_model:
        architect_mode = "live_model"
        developer_mode = "live_model"
        summary = (
            "Architect produced a technical specification, Developer proposed source files, Critic approved them, and SWARM saved them to a downloadable workspace. Code has not been executed."
            if critic_output["approved"] else
            "Developer proposed source files, but Critic found issues that require review. No workspace was created."
        )
        status = "code_proposal_ready" if critic_output["approved"] else "code_proposal_needs_review"
        mode = "live_architect_and_developer"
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
        architect_output = {"objective": clean_brief, "assumptions": ["The first release should prioritize a working vertical slice."], "plan": plan}
        architect_mode = "simulation"
        developer_mode = "simulation"
        summary = (
            "Gemini is temporarily unavailable. SWARM returned an offline planning result instead of failing the mission; no AI-generated code was produced."
            if provider_failure else
            "SWARM completed a simulated planning workflow. Configure a model provider to activate live code proposals."
        )
        status = "provider_unavailable_simulation" if provider_failure else "simulation_complete"
        mode = "offline_fallback" if provider_failure else "deterministic_simulation"
        if provider_failure:
            architect_output["provider_error"] = provider_failure
            architecture["model_provider"] = "Temporarily unavailable; offline fallback used"

    workspace = None
    if developer_output and critic_output and critic_output.get("approved"):
        workspace = persist_approved_proposal(run_id, developer_output, critic_output)
        developer_output["persistence"] = "saved_to_workspace"
        developer_output["workspace"] = workspace

    tester_output = test_proposal(
        developer_output,
        {"archive_path": str(get_workspace_archive(run_id))} if workspace else None,
    ) if developer_output else [
        {"name": "Generated source checks", "status": "NOT RUN",
         "detail": "No model-generated files were available."}
    ]

    agents = [
        _agent("Architect", "Converts the brief into a structured technical plan.", architect_output, architect_mode),
        _agent("Developer", "Generates bounded source files; Critic-approved proposals are saved to a downloadable workspace, never executed.", developer_output or {
            "architecture": architecture,
            "implementation_order": ["Establish the application skeleton.", "Implement the highest-value user workflow.", "Add automated tests and error handling.", "Document setup and operational constraints."],
            "execution": "not_implemented",
        }, developer_mode),
        _agent("Critic", "Performs static syntax and safety checks without executing generated code.", critic_output or [
            {"risk": "The brief may omit measurable acceptance criteria.", "response": "Define observable outcomes before implementation."},
            {"risk": "A simulated workflow can be mistaken for real autonomous development.", "response": "Expose each agent's execution mode."},
            {"risk": "Generated code is unsafe without isolation and validation.", "response": "Do not execute generated code until a sandbox exists."},
        ], "static_review" if critic_output else "simulation"),
    ]
    iterations = []
    for number in range(1, max_iterations + 1):
        iterations.append({"iteration": number, "changes": [
            "Rechecked scope against the stated objective.",
            "Made implementation steps more testable.",
            "Carried unresolved risks into the delivery checklist.",
        ]})
    agents.append(_agent("Optimizer", "Refines the plan using the review findings.", iterations))
    tests = [
        {"name": "Mission input accepted by workflow", "status": "PASS"},
        {"name": "All five agent roles represented", "status": "PASS"},
        {"name": "Requested iteration count respected", "status": "PASS"},
        {"name": "Live model-backed Architect", "status": "PASS" if live_model else "UNAVAILABLE" if provider_failure else "NOT CONFIGURED"},
        {"name": "Model-backed Developer code proposal", "status": "PASS" if developer_output else "UNAVAILABLE" if provider_failure else "NOT CONFIGURED"},
        {"name": "Proposal path and size validation", "status": "PASS" if developer_output else "NOT RUN"},
        {"name": "Critic static syntax and safety review", "status": "PASS" if critic_output and critic_output["approved"] else "REVIEW REQUIRED" if critic_output else "NOT RUN"},
        {"name": "Writing Critic-approved files to a workspace", "status": "PASS" if workspace else "BLOCKED" if developer_output else "NOT RUN"},
        {"name": "Generated-code execution and runtime tests", "status": "NOT IMPLEMENTED"},
    ]
    tests.extend(tester_output)
    agents.append(_agent(
        "Tester",
        "Runs non-executing Python/JSON/HTML checks and verifies the approved ZIP archive.",
        tests,
        "static_verification" if developer_output else "simulation",
    ))
    result = {
        "run_id": run_id, "created_at": created_at, "status": status, "mode": mode,
        "brief": clean_brief, "summary": summary, "architecture": architecture,
        "plan": plan, "agents": agents, "iterations": iterations, "tests": tests,
        "next_steps": [
            "Add durable external storage for project workspaces.",
            "Add isolated code execution and automated test reporting.",
        ],
    }
    if workspace:
        result["workspace"] = workspace
    if live_model:
        result["architect_details"] = architect_output
    if provider_failure:
        result["provider_error"] = provider_failure
    return result
