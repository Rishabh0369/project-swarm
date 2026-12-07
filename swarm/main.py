from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .model_provider import ModelProviderError, provider_status
from .orchestrator import run_swarm
from .workspace import get_workspace_archive\nfrom .jobs import create_job, execute_job, get_job

app = FastAPI(title="Project SWARM", version="0.2.0")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ProjectRequest(BaseModel):
    brief: str = Field(min_length=10, max_length=3000)
    max_iterations: int = Field(default=2, ge=1, le=3)


@app.get("/")
def home():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": "Project SWARM",
        "version": "0.2.0",
        "model": provider_status(),
    }


@app.get("/api/providers")
def providers():
    return provider_status()


@app.post("/api/run")
def create_run(request: ProjectRequest):
    try:
        return run_swarm(request.brief, request.max_iterations)
    except ModelProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=f"Model output validation failed: {exc}") from exc


@app.post("/api/runs", status_code=202)
def create_background_run(request: ProjectRequest, background_tasks: BackgroundTasks):
    job_id = create_job()
    background_tasks.add_task(execute_job, job_id, request.brief, request.max_iterations)
    return {"job_id": job_id, "status": "queued", "poll_url": f"/api/runs/{job_id}"}


@app.get("/api/runs/{job_id}")
def read_background_run(job_id: str):
    job = get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Mission job not found or expired.")
    return job


@app.get("/api/workspaces/{run_id}/download")
def download_workspace(run_id: str):
    try:
        archive = get_workspace_archive(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(archive, media_type="application/zip", filename=f"swarm-{run_id}.zip")
