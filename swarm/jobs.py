"""In-memory background mission jobs for long-running model workflows."""
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4

from .orchestrator import run_swarm

_LOCK = RLock()
_JOBS = {}
_MAX_RETAINED = 40


def create_job() -> str:
    job_id = str(uuid4())
    with _LOCK:
        _JOBS[job_id] = {
            "job_id": job_id,
            "status": "queued",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "result": None,
            "error": None,
        }
        completed = [key for key, value in _JOBS.items()
                     if value["status"] in {"completed", "failed"}]
        while len(_JOBS) > _MAX_RETAINED and completed:
            _JOBS.pop(completed.pop(0), None)
    return job_id


def execute_job(job_id: str, brief: str, max_iterations: int):
    with _LOCK:
        job = _JOBS.get(job_id)
        if job is None:
            return
        job["status"] = "running"
        job["started_at"] = datetime.now(timezone.utc).isoformat()
    try:
        result = run_swarm(brief, max_iterations)
        with _LOCK:
            job = _JOBS.get(job_id)
            if job is not None:
                job["result"] = result
                job["status"] = "completed"
                job["finished_at"] = datetime.now(timezone.utc).isoformat()
    except Exception as exc:
        with _LOCK:
            job = _JOBS.get(job_id)
            if job is not None:
                job["error"] = str(exc)[:1200]
                job["status"] = "failed"
                job["finished_at"] = datetime.now(timezone.utc).isoformat()


def get_job(job_id: str):
    with _LOCK:
        job = _JOBS.get(job_id)
        return dict(job) if job else None
