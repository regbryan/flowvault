import json
import subprocess


def list_orgs() -> list[dict]:
    """
    Return connected SFDX orgs as a list of {alias, username} dicts.
    Returns [] if sf CLI is not available or returns an error.
    """
    try:
        result = subprocess.run(
            ["sf", "org", "list", "--json"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        data = json.loads(result.stdout)
        all_orgs = (
            data.get("result", {}).get("nonScratchOrgs", [])
            + data.get("result", {}).get("scratchOrgs", [])
        )
        return [
            {"alias": o.get("alias", ""), "username": o.get("username", "")}
            for o in all_orgs
            if o.get("alias")
        ]
    except Exception:
        return []
