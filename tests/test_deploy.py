import json
import threading
import deploy
from unittest.mock import patch, MagicMock
from pathlib import Path


def test_start_deploy_returns_job_id(tmp_path):
    xml_path = tmp_path / "MyFlow.flow-meta.xml"
    xml_path.write_text("<Flow/>")
    with patch("deploy.subprocess.Popen") as mock_popen:
        proc = MagicMock()
        proc.communicate.return_value = ("Deploy succeeded", "")
        proc.returncode = 0
        mock_popen.return_value = proc
        job_id = deploy.start_deploy(xml_path, "client-acme", tmp_path)
    assert isinstance(job_id, str)
    assert len(job_id) > 0


def test_get_status_is_running_before_thread_finishes(tmp_path):
    """The job must be in 'running' state immediately after start_deploy returns."""
    xml_path = tmp_path / "MyFlow.flow-meta.xml"
    xml_path.write_text("<Flow/>")
    barrier = threading.Barrier(2)  # main thread + worker thread both must arrive

    def slow_communicate():
        barrier.wait()  # worker signals it's started, then waits for main to check
        return ("Deploy done", "")

    with patch("deploy.subprocess.Popen") as mock_popen:
        proc = MagicMock()
        proc.communicate.side_effect = slow_communicate
        proc.returncode = 0
        mock_popen.return_value = proc
        job_id = deploy.start_deploy(xml_path, "client-acme", tmp_path)
        status = deploy.get_status(job_id)
        assert status["status"] == "running", f"Expected 'running', got {status['status']}"
        barrier.wait()  # release the worker thread


def test_get_status_unknown_job():
    result = deploy.get_status("nonexistent-job-id")
    assert result["status"] == "error"
    assert "not found" in result["error"].lower()


def test_append_history_writes_json(tmp_path):
    history_file = tmp_path / "deploy_history.json"
    deploy.append_history(
        history_file=history_file,
        flow_name="LeadAssignment",
        org_alias="client-acme",
        result="success",
        output="Deploy succeeded",
    )
    data = json.loads(history_file.read_text())
    assert isinstance(data, list)
    assert data[0]["flow_name"] == "LeadAssignment"
    assert data[0]["org_alias"] == "client-acme"
    assert data[0]["result"] == "success"
    assert "timestamp" in data[0]


def test_append_history_accumulates_records(tmp_path):
    """Calling append_history twice must produce a list with 2 entries, not overwrite."""
    history_file = tmp_path / "deploy_history.json"
    deploy.append_history(history_file=history_file, flow_name="Flow1",
                          org_alias="org-a", result="success", output="ok")
    deploy.append_history(history_file=history_file, flow_name="Flow2",
                          org_alias="org-b", result="error", output="err")
    data = json.loads(history_file.read_text())
    assert len(data) == 2
    assert data[0]["flow_name"] == "Flow1"
    assert data[1]["flow_name"] == "Flow2"
