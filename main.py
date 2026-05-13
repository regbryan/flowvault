"""
FlowVault — FastAPI entry point.

On startup: ensures the flow library repo is cloned locally.
Routes: see API contract in the design spec.
"""
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import config
import repo
import flow_store
import orgs as orgs_module
import deploy as deploy_module
import retrieve as retrieve_module
import flow_parser
import svg_builder

BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="FlowVault")

# Serve static files (CSS, JS, etc.)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.on_event("startup")
def startup():
    """Clone the flow library repo if not already present."""
    try:
        repo.ensure_cloned(config.REPO_URL, config.REPO_LOCAL_PATH)
    except Exception as e:
        print(f"[FlowVault] Warning: could not clone repo: {e}")
        print("[FlowVault] Set FLOWVAULT_REPO_PATH to an existing local clone to skip cloning.")


@app.get("/", response_class=HTMLResponse)
def index():
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


# --- Flow Library ---

@app.get("/flows")
def list_flows(category: str = None):
    return flow_store.list_flows(category=category)


@app.get("/flows/{category}/{flow_id}")
def get_flow(category: str, flow_id: str):
    detail = flow_store.get_flow(category, flow_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Flow not found")
    detail["svg"] = svg_builder.build_svg(
        detail.get("nodes", []),
        detail.get("connectors", []),
    )
    return detail


@app.get("/flows/{category}/{flow_id}/xml")
def get_flow_xml(category: str, flow_id: str):
    xml_path = flow_store.get_flow_xml_path(category, flow_id)
    if not xml_path.exists():
        raise HTTPException(status_code=404, detail="Flow XML not found")
    return FileResponse(
        path=str(xml_path),
        media_type="application/xml",
        filename=f"{flow_id}.flow-meta.xml",
    )


# --- Deploy ---

class DeployRequest(BaseModel):
    org_alias: str


@app.post("/flows/{category}/{flow_id}/deploy")
def deploy_flow(category: str, flow_id: str, body: DeployRequest):
    xml_path = flow_store.get_flow_xml_path(category, flow_id)
    if not xml_path.exists():
        raise HTTPException(status_code=404, detail="Flow XML not found")
    job_id = deploy_module.start_deploy(xml_path, body.org_alias)
    return {"job_id": job_id}


@app.get("/deploy/{job_id}")
def poll_deploy(job_id: str):
    return deploy_module.get_status(job_id)


# --- Retrieve from Org ---

class RetrieveRequest(BaseModel):
    flow_api_name: str
    org_alias: str


@app.post("/retrieve")
def retrieve_flow(body: RetrieveRequest):
    job_id = retrieve_module.start_retrieve(body.flow_api_name, body.org_alias)
    return {"job_id": job_id}


@app.get("/retrieve/{job_id}")
def poll_retrieve(job_id: str):
    return retrieve_module.get_status(job_id)


@app.get("/retrieved")
def list_retrieved():
    return retrieve_module.list_retrieved()


@app.get("/retrieved/{flow_api_name}")
def inspect_retrieved(flow_api_name: str):
    path = retrieve_module.retrieved_path(flow_api_name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Retrieved flow not found")
    detail = flow_parser.parse_flow_xml(path)
    detail["svg"] = svg_builder.build_svg(
        detail.get("nodes", []),
        detail.get("connectors", []),
    )
    return detail


@app.get("/retrieved/{flow_api_name}/xml")
def retrieved_xml(flow_api_name: str):
    path = retrieve_module.retrieved_path(flow_api_name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Retrieved flow not found")
    return FileResponse(
        path=str(path),
        media_type="application/xml",
        filename=f"{flow_api_name}.flow-meta.xml",
    )


@app.post("/retrieved/{flow_api_name}/deploy")
def redeploy_retrieved(flow_api_name: str, body: DeployRequest):
    path = retrieve_module.retrieved_path(flow_api_name)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Retrieved flow not found")
    job_id = deploy_module.start_deploy(path, body.org_alias)
    return {"job_id": job_id}


# --- Orgs ---

@app.get("/orgs")
def list_orgs():
    return orgs_module.list_orgs()


# --- Refresh ---

@app.post("/refresh")
def refresh():
    try:
        output = repo.pull(config.REPO_LOCAL_PATH)
        return {"status": "ok", "output": output}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
