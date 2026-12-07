"""Model-backed Developer Agent that proposes files without executing them."""
import json
from pathlib import PurePosixPath

from .model_provider import generate_text


MAX_FILES = 5
MAX_FILE_CHARS = 12000
MAX_TOTAL_CHARS = 30000
BLOCKED_NAMES = {".env", ".env.local", "id_rsa", "id_ed25519"}


def _parse_json(raw: str) -> dict:
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start, end = raw.find("{"), raw.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("Developer response was not valid JSON.")
        return json.loads(raw[start:end + 1])


def _validate_path(value: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\\" in value:
        raise ValueError("Developer returned an invalid file path.")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ValueError("Developer returned an unsafe file path.")
    if any(part == ".git" for part in path.parts) or path.name in BLOCKED_NAMES:
        raise ValueError("Developer attempted to write to a protected path.")
    return path.as_posix()


def generate_code_proposal(brief: str, architect_spec: dict) -> dict:
    """Generate a bounded, reviewable set of proposed files; never write or run them."""
    prompt = f"""You are SWARM's Developer Agent. Produce a minimal, coherent first implementation
for the user's software objective. Return ONLY JSON with exactly these keys:
summary (string), files (array of objects with path and content strings),
verification_plan (array of non-empty strings).
Generate between 1 and 5 complete files. Keep each file under 12000 characters
and all file contents combined under 30000 characters. Prefer a small runnable
vertical slice over scaffolding. Include basic validation and error handling.
Do not include secrets, API keys, .env files, credentials, or destructive commands.
Do not claim that files were written, code was executed, or tests passed.
Use relative repository paths only.

USER BRIEF:
{brief}

ARCHITECT SPECIFICATION:
{json.dumps(architect_spec, ensure_ascii=False)[:10000]}"""
    parsed = _parse_json(generate_text(prompt))
    if not isinstance(parsed, dict):
        raise ValueError("Developer response must be a JSON object.")
    if not isinstance(parsed.get("summary"), str) or not parsed["summary"].strip():
        raise ValueError("Developer response is missing a summary.")
    files = parsed.get("files")
    if not isinstance(files, list) or not 1 <= len(files) <= MAX_FILES:
        raise ValueError(f"Developer must propose between 1 and {MAX_FILES} files.")
    validated, seen, total = [], set(), 0
    for item in files:
        if not isinstance(item, dict):
            raise ValueError("Each Developer file must be an object.")
        path = _validate_path(item.get("path"))
        content = item.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValueError(f"Developer returned empty content for {path}.")
        if len(content) > MAX_FILE_CHARS:
            raise ValueError(f"Developer file {path} exceeds the per-file size limit.")
        if path in seen:
            raise ValueError(f"Developer returned duplicate path: {path}.")
        seen.add(path)
        total += len(content)
        validated.append({"path": path, "content": content})
    if total > MAX_TOTAL_CHARS:
        raise ValueError("Developer proposal exceeds the total content size limit.")
    checks = parsed.get("verification_plan")
    if not isinstance(checks, list) or not checks or not all(
        isinstance(item, str) and item.strip() for item in checks
    ):
        raise ValueError("Developer verification_plan must be a non-empty string array.")
    return {
        "summary": parsed["summary"].strip(),
        "files": validated,
        "verification_plan": checks[:10],
        "execution": "not_executed",
        "persistence": "proposal_only",
    }



def repair_code_proposal(brief: str, architect_spec: dict, current_proposal: dict, findings: list) -> dict:
    """Ask the Developer to repair the reviewed proposal; output is revalidated."""
    repair_spec = dict(architect_spec)
    repair_spec["repair_context"] = {
        "instruction": "This is a repair pass, not a fresh project. Preserve working behavior and fix every listed finding.",
        "current_files": current_proposal.get("files", []),
        "critic_findings": findings,
    }
    repair_brief = (
        "REPAIR THE CURRENT IMPLEMENTATION. Keep the same product objective. "
        "Return complete replacement files for changed files and retain required unchanged files. "
        "Resolve every Critic finding without introducing new risky behavior.\n\n"
        + brief
    )
    repaired = generate_code_proposal(repair_brief, repair_spec)
    repaired["repair_pass"] = True
    repaired["repaired_findings"] = len(findings)
    return repaired
