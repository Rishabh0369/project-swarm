"""Safe, bounded persistence for Critic-approved SWARM proposals."""
import json, os, shutil, tempfile, zipfile
from pathlib import Path, PurePosixPath
from uuid import UUID

DEFAULT_ROOT=Path(os.getenv("SWARM_WORKSPACE_DIR","/tmp/swarm-workspaces"))
BLOCKED_NAMES={".env",".env.local","id_rsa","id_ed25519"}

def _safe_run_id(run_id):
    try: return str(UUID(run_id))
    except (ValueError,TypeError,AttributeError) as exc: raise ValueError("Invalid workspace run ID.") from exc

def _safe_relative_path(value):
    if not isinstance(value,str) or not value.strip() or "\\" in value: raise ValueError("Invalid generated file path.")
    path=PurePosixPath(value)
    if path.is_absolute() or any(part in {"",".",".."} for part in path.parts): raise ValueError("Unsafe generated file path.")
    if any(part==".git" for part in path.parts) or path.name in BLOCKED_NAMES: raise ValueError("Generated file path is protected.")
    return path

def persist_approved_proposal(run_id,proposal,review):
    safe_id=_safe_run_id(run_id)
    if not isinstance(review,dict) or review.get("approved") is not True: raise ValueError("Only Critic-approved proposals can be persisted.")
    files=proposal.get("files") if isinstance(proposal,dict) else None
    if not isinstance(files,list) or not 1<=len(files)<=5: raise ValueError("Proposal must contain between 1 and 5 files.")
    validated=[]; seen=set(); total=0
    for item in files:
        if not isinstance(item,dict): raise ValueError("Invalid proposal file.")
        relative=_safe_relative_path(item.get("path")); content=item.get("content")
        if not isinstance(content,str) or not content.strip(): raise ValueError("Generated files cannot be empty.")
        if len(content)>12000: raise ValueError("Generated file exceeds the size limit.")
        key=relative.as_posix()
        if key in seen: raise ValueError("Duplicate generated file path.")
        seen.add(key); total+=len(content); validated.append((relative,content))
    if total>30000: raise ValueError("Proposal exceeds the total workspace size limit.")
    root=Path(os.getenv("SWARM_WORKSPACE_DIR",str(DEFAULT_ROOT))).resolve(); root.mkdir(parents=True,exist_ok=True)
    workspace=root/safe_id
    if workspace.exists(): raise ValueError("Workspace already exists for this run.")
    staging=Path(tempfile.mkdtemp(prefix=f".{safe_id}-",dir=str(root)))
    try:
        project=staging/"project"; project.mkdir()
        for relative,content in validated:
            target=project.joinpath(*relative.parts); target.parent.mkdir(parents=True,exist_ok=True); target.write_text(content,encoding="utf-8")
        manifest={"run_id":safe_id,"file_count":len(validated),"total_characters":total,"review_status":review.get("status","review_passed"),"execution":"not_executed","created_files":[p.as_posix() for p,_ in validated]}
        (staging/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
        with zipfile.ZipFile(staging/"project.zip","w",zipfile.ZIP_DEFLATED) as bundle:
            for relative,_ in validated: bundle.write(project.joinpath(*relative.parts),relative.as_posix())
            bundle.write(staging/"manifest.json","manifest.json")
        staging.rename(workspace)
    except Exception:
        shutil.rmtree(staging,ignore_errors=True); raise
    return {**manifest,"download_url":f"/api/workspaces/{safe_id}/download","storage":"local_ephemeral","note":"Saved on this service instance; may be lost on restart or redeploy. Code was not executed."}

def get_workspace_archive(run_id):
    safe_id=_safe_run_id(run_id); root=Path(os.getenv("SWARM_WORKSPACE_DIR",str(DEFAULT_ROOT))).resolve()
    archive=(root/safe_id/"project.zip").resolve()
    if archive.parent.parent!=root or not archive.is_file(): raise FileNotFoundError("Workspace archive not found.")
    return archive
