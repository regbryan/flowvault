import orgs
from unittest.mock import patch, MagicMock
import json


FAKE_SF_OUTPUT = json.dumps({
    "result": {
        "nonScratchOrgs": [
            {"alias": "client-acme", "username": "admin@acme.com", "connectedStatus": "Connected"},
            {"alias": "client-beta", "username": "admin@beta.com", "connectedStatus": "Connected"},
        ],
        "scratchOrgs": []
    }
})


def test_list_orgs_returns_list():
    with patch("orgs.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout=FAKE_SF_OUTPUT)
        result = orgs.list_orgs()
    assert isinstance(result, list)
    assert len(result) == 2


def test_list_orgs_has_alias_and_username():
    with patch("orgs.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout=FAKE_SF_OUTPUT)
        result = orgs.list_orgs()
    assert result[0]["alias"] == "client-acme"
    assert result[0]["username"] == "admin@acme.com"


def test_list_orgs_returns_empty_on_error():
    with patch("orgs.subprocess.run") as mock_run:
        mock_run.side_effect = Exception("sf not found")
        result = orgs.list_orgs()
    assert result == []
