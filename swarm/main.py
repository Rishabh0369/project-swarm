from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .model_provider import ModelProviderError, provider_status
from .orchestrator import run_swarm
from .workspace import get_workspace_archive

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


@app.get("/api/workspaces/{run_id}/download")
def download_workspace(run_id: str):
    try:
        archive = get_workspace_archive(run_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(archive, media_type="application/zip", filename=f"swarm-{run_id}.zip")
