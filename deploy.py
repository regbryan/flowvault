"""
Async SFDX deploy engine.

start_deploy() launches sf project deploy start in a background thread
and returns a job_id immediately. get_status(job_id) polls the in-memory
store. On completion, the result is appended to deploy_history.json.
"""
import json
import subprocess
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from config import HISTORY_FILE

# In-memory job store: { job_id: { status, output, error } }
_jobs: dict[str, dict] = {}
_lock = threading.Lock()


def start_deploy(xml_path: Path, org_alias: str, history_file: Path = HISTORY_FILE) -> str:
    """
    Start an async SFDX deploy. Returns a job_id immediately.
    xml_path: full path to the .flow-meta.xml file to deploy.
    """
    job_id = str(uuid.uuid4())
    with _lock:
        _jobs[job_id] = {"status": "running", "output": "", "error": None}

    def _run():
        try:
            proc = subprocess.Popen(
                [
                    "sf", "project", "deploy", "start",
                    "--source-dir", str(xml_path),
                    "--target-org", org_alias,
                    "--json",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            output, _ = proc.communicate()
            success = proc.returncode == 0
            with _lock:
                _jobs[job_id]["status"] = "success" if success else "error"
                _jobs[job_id]["output"] = output
                _jobs[job_id]["error"] = None if success else output
            append_history(
                history_file=history_file,
                flow_name=xml_path.stem.replace(".flow-meta", ""),
                org_alias=org_alias,
                result="success" if success else "error",
                output=output,
            )
        except Exception as exc:
            with _lock:
                _jobs[job_id]["status"] = "error"
                _jobs[job_id]["error"] = str(exc)

    threading.Thread(target=_run, daemon=True).start()
    return job_id


def get_status(job_id: str) -> dict:
    """Return { status, output, error } for a job_id."""
    with _lock:
        job = _jobs.get(job_id)
    if job is None:
        return {"status": "error", "output": "", "error": f"Job {job_id} not found"}
    return dict(job)


def append_history(
    history_file: Path,
    flow_name: str,
    org_alias: str,
    result: str,
    output: str,
) -> None:
    """Append a deploy record to deploy_history.json."""
    record = {
        "flow_name": flow_name,
        "org_alias": org_alias,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "result": result,
        "output": output,
    }
    if history_file.exists():
        data = json.loads(history_file.read_text(encoding="utf-8"))
    else:
        data = []
    data.append(record)
    history_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
