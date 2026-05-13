"""
Reads flow data from the local GitHub repo clone.
Each flow has:
  flows/<category>/FlowName.flow-meta.xml  — source of truth
  flows/<category>/FlowName.json           — parsed display data (preferred)
If the JSON is absent, falls back to parsing the XML directly.
"""
import json
from pathlib import Path
from typing import Optional
from config import REPO_LOCAL_PATH, CATEGORIES
import flow_parser

# Exposed as a module-level variable so tests can monkeypatch it
REPO_PATH: Path = REPO_LOCAL_PATH


def _flows_dir() -> Path:
    return REPO_PATH / "flows"


def list_flows(category: Optional[str] = None) -> list[dict]:
    """Return summary dicts for all flows, optionally filtered by category."""
    results = []
    cats = [category] if category else CATEGORIES
    for cat in cats:
        cat_dir = _flows_dir() / cat
        if not cat_dir.exists():
            continue
        for xml_file in sorted(cat_dir.glob("*.flow-meta.xml")):
            flow_id = xml_file.stem.replace(".flow-meta", "")
            json_file = xml_file.with_suffix("").with_suffix(".json")
            if json_file.exists():
                data = json.loads(json_file.read_text(encoding="utf-8"))
            else:
                data = flow_parser.parse_flow_xml(xml_file)
                data["flow_id"] = flow_id
                data["category"] = cat
            results.append({
                "flow_id": data.get("flow_id", flow_id),
                "category": data.get("category", cat),
                "label": data.get("label", flow_id),
                "process_type": data.get("process_type", ""),
                "trigger_object": data.get("trigger_object", ""),
                "api_version": data.get("api_version", ""),
            })
    return results


def get_flow(category: str, flow_id: str) -> Optional[dict]:
    """Return full flow detail dict, or None if not found."""
    cat_dir = _flows_dir() / category
    json_file = cat_dir / f"{flow_id}.json"
    xml_file = cat_dir / f"{flow_id}.flow-meta.xml"

    if json_file.exists():
        data = json.loads(json_file.read_text(encoding="utf-8"))
        data.setdefault("flow_id", flow_id)
        data.setdefault("category", category)
        return data
    if xml_file.exists():
        data = flow_parser.parse_flow_xml(xml_file)
        data["flow_id"] = flow_id
        data["category"] = category
        return data
    return None


def get_flow_xml_path(category: str, flow_id: str) -> Path:
    """Return the path to the .flow-meta.xml file."""
    return _flows_dir() / category / f"{flow_id}.flow-meta.xml"
