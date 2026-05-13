"""
Async SFDX retrieve engine.

start_retrieve() launches `sf project retrieve start` in a background thread
and returns a job_id immediately. get_status(job_id) polls the in-memory store.

Retrieved flow lands at:
  <workspace>/force-app/main/default/flows/<FlowApiName>.flow-meta.xml

The workspace is a minimal SFDX project (auto-created on first use) so the
sf CLI has somewhere valid to write into.
"""
import json
import subprocess
import threading
import uuid
from pathlib import Path

from config import BASE_DIR

WORKSPACE = BASE_DIR / "retrieved_flows"
FLOWS_SUBPATH = Path("force-app/main/default/flows")

_jobs: dict[str, dict] = {}
_lock = threading.Lock()


def ensure_workspace(workspace: Path = WORKSPACE) -> Path:
    """Create a minimal SFDX project layout so `sf project retrieve start` works."""
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / FLOWS_SUBPATH).mkdir(parents=True, exist_ok=True)
    project_json = workspace / "sfdx-project.json"
    if not project_json.exists():
        project_json.write_text(json.dumps({
            "packageDirectories": [{"path": "force-app", "default": True}],
            "namespace": "",
            "sfdcLoginUrl": "https://login.salesforce.com",
            "sourceApiVersion": "61.0",
        }, indent=2), encoding="utf-8")
    return workspace


def retrieved_path(flow_api_name: str, workspace: Path = WORKSPACE) -> Path:
    return workspace / FLOWS_SUBPATH / f"{flow_api_name}.flow-meta.xml"


def start_retrieve(flow_api_name: str, org_alias: str, workspace: Path = WORKSPACE) -> str:
    """
    Start an async SFDX retrieve for a single Flow. Returns a job_id immediately.
    """
    ensure_workspace(workspace)
    job_id = str(uuid.uuid4())
    with _lock:
        _jobs[job_id] = {
            "status": "running",
            "output": "",
            "error": None,
            "flow_api_name": flow_api_name,
            "path": str(retrieved_path(flow_api_name, workspace)),
        }

    def _run():
        try:
            proc = subprocess.Popen(
                [
                    "sf", "project", "retrieve", "start",
                    "--metadata", f"Flow:{flow_api_name}",
                    "--target-org", org_alias,
                    "--json",
                ],
                cwd=str(workspace),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            output, _ = proc.communicate()
            file_path = retrieved_path(flow_api_name, workspace)
            success = proc.returncode == 0 and file_path.exists()
            with _lock:
                _jobs[job_id]["status"] = "success" if success else "error"
                _jobs[job_id]["output"] = output
                if not success:
                    _jobs[job_id]["error"] = output or f"Retrieved file not found at {file_path}"
        except Exception as exc:
            with _lock:
                _jobs[job_id]["status"] = "error"
                _jobs[job_id]["error"] = str(exc)

    threading.Thread(target=_run, daemon=True).start()
    return job_id


def get_status(job_id: str) -> dict:
    with _lock:
        job = _jobs.get(job_id)
    if job is None:
        return {"status": "error", "output": "", "error": f"Job {job_id} not found"}
    return dict(job)


def list_retrieved(workspace: Path = WORKSPACE) -> list[dict]:
    """List all flows that have been retrieved into the workspace."""
    flows_dir = workspace / FLOWS_SUBPATH
    if not flows_dir.exists():
        return []
    out = []
    for p in sorted(flows_dir.glob("*.flow-meta.xml")):
        out.append({
            "flow_api_name": p.name.replace(".flow-meta.xml", ""),
            "path": str(p),
            "size": p.stat().st_size,
        })
    return out
