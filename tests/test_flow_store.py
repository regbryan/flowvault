from pathlib import Path
import flow_store

# sample_flows/ mimics the repo root; flow_store._flows_dir() returns REPO_PATH / "flows"
# so we point REPO_PATH at sample_flows/ and the data lives at sample_flows/flows/Lead/
SAMPLE_ROOT = Path(__file__).parent.parent / "sample_flows"


def test_list_flows_returns_list(monkeypatch):
    monkeypatch.setattr(flow_store, "REPO_PATH", SAMPLE_ROOT)
    result = flow_store.list_flows()
    assert isinstance(result, list)
    assert len(result) >= 1


def test_list_flows_has_required_fields(monkeypatch):
    monkeypatch.setattr(flow_store, "REPO_PATH", SAMPLE_ROOT)
    flows = flow_store.list_flows()
    flow = flows[0]
    assert "flow_id" in flow
    assert "category" in flow
    assert "label" in flow
    assert "process_type" in flow


def test_list_flows_filter_by_category(monkeypatch):
    monkeypatch.setattr(flow_store, "REPO_PATH", SAMPLE_ROOT)
    flows = flow_store.list_flows(category="Lead")
    assert all(f["category"] == "Lead" for f in flows)


def test_get_flow_returns_detail(monkeypatch):
    monkeypatch.setattr(flow_store, "REPO_PATH", SAMPLE_ROOT)
    detail = flow_store.get_flow("Lead", "LeadAssignment")
    assert detail is not None
    assert detail["label"] == "Lead Assignment"
    assert "variables" in detail
    assert "nodes" in detail


def test_get_flow_returns_none_for_missing(monkeypatch):
    monkeypatch.setattr(flow_store, "REPO_PATH", SAMPLE_ROOT)
    result = flow_store.get_flow("Lead", "NonExistentFlow")
    assert result is None


def test_get_flow_xml_path(monkeypatch):
    monkeypatch.setattr(flow_store, "REPO_PATH", SAMPLE_ROOT)
    path = flow_store.get_flow_xml_path("Lead", "LeadAssignment")
    assert path.exists()
    assert path.suffix == ".xml"
