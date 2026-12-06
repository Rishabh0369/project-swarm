from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .orchestrator import run_swarm

app = FastAPI(title="Project SWARM", version="0.1.0")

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
        "version": "0.1.0",
    }


@app.post("/api/run")
def create_run(request: ProjectRequest):
    return run_swarm(request.brief, request.max_iterations)
