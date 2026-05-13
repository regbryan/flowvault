import threading
import retrieve
from unittest.mock import patch, MagicMock


def test_ensure_workspace_creates_sfdx_project(tmp_path):
    retrieve.ensure_workspace(tmp_path)
    assert (tmp_path / "sfdx-project.json").exists()
    assert (tmp_path / "force-app" / "main" / "default" / "flows").is_dir()


def test_start_retrieve_returns_job_id_and_success(tmp_path):
    flow_name = "MyFlow"
    target_file = retrieve.retrieved_path(flow_name, tmp_path)

    def fake_communicate():
        # Simulate the sf CLI writing the retrieved file
        target_file.parent.mkdir(parents=True, exist_ok=True)
        target_file.write_text("<Flow/>", encoding="utf-8")
        return ('{"status":0}', "")

    with patch("retrieve.subprocess.Popen") as mock_popen:
        proc = MagicMock()
        proc.communicate.side_effect = fake_communicate
        proc.returncode = 0
        mock_popen.return_value = proc
        job_id = retrieve.start_retrieve(flow_name, "client-acme", tmp_path)
        # Wait for background thread to finish
        for t in threading.enumerate():
            if t is not threading.current_thread() and t.daemon:
                t.join(timeout=2)
        status = retrieve.get_status(job_id)

    assert isinstance(job_id, str)
    assert status["status"] == "success"
    assert status["flow_api_name"] == flow_name


def test_start_retrieve_marks_error_when_file_missing(tmp_path):
    with patch("retrieve.subprocess.Popen") as mock_popen:
        proc = MagicMock()
        proc.communicate.return_value = ("retrieve failed", "")
        proc.returncode = 1
        mock_popen.return_value = proc
        job_id = retrieve.start_retrieve("DoesNotExist", "client-acme", tmp_path)
        for t in threading.enumerate():
            if t is not threading.current_thread() and t.daemon:
                t.join(timeout=2)
        status = retrieve.get_status(job_id)

    assert status["status"] == "error"
    assert status["error"]


def test_get_status_unknown_job():
    result = retrieve.get_status("nope")
    assert result["status"] == "error"
    assert "not found" in result["error"].lower()


def test_list_retrieved(tmp_path):
    flows_dir = tmp_path / "force-app" / "main" / "default" / "flows"
    flows_dir.mkdir(parents=True)
    (flows_dir / "A.flow-meta.xml").write_text("<Flow/>")
    (flows_dir / "B.flow-meta.xml").write_text("<Flow/>")
    result = retrieve.list_retrieved(tmp_path)
    names = [r["flow_api_name"] for r in result]
    assert names == ["A", "B"]
