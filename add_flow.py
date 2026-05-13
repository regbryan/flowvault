"""
add_flow.py — Add a Salesforce Flow to the FlowVault library.

Usage:
  python add_flow.py --flow LeadAssignment --category Lead --org client-acme
  python add_flow.py --flow LeadAssignment --category Lead --org client-acme --no-commit

What it does:
  1. Retrieves the flow XML from the target org via SFDX
  2. Copies the .flow-meta.xml into the library repo under flows/<category>/
  3. Parses the XML to generate the companion .json
  4. Commits both files to the library repo (unless --no-commit)

Prerequisites:
  - sf CLI installed and authenticated to the target org
  - FLOWVAULT_REPO_PATH set (or edit config.py) pointing at the local library repo clone
  - Run from inside the flowvault/ directory
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Add flowvault/ to path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent))
import flow_parser
from config import REPO_LOCAL_PATH, CATEGORIES


def retrieve_flow(flow_name: str, org_alias: str, tmp_dir: Path) -> Path:
    """
    Run sf project retrieve start to pull a single flow into a temp project dir.
    Returns the path to the retrieved .flow-meta.xml file.
    """
    print(f"  Retrieving Flow:{flow_name} from org '{org_alias}'…")

    # SFDX needs a sfdx-project.json to retrieve into
    project_json = tmp_dir / "sfdx-project.json"
    project_json.write_text(json.dumps({
        "packageDirectories": [{"path": "force-app", "default": True}],
        "sourceApiVersion": "59.0"
    }))

    result = subprocess.run(
        [
            "sf", "project", "retrieve", "start",
            "--metadata", f"Flow:{flow_name}",
            "--target-org", org_alias,
        ],
        cwd=str(tmp_dir),
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        print(f"\n  ERROR: sf retrieve failed:\n{result.stderr or result.stdout}")
        sys.exit(1)

    # SFDX places retrieved flows at force-app/main/default/flows/
    xml_path = tmp_dir / "force-app" / "main" / "default" / "flows" / f"{flow_name}.flow-meta.xml"
    if not xml_path.exists():
        # Search recursively in case the project structure differs
        matches = list(tmp_dir.rglob(f"{flow_name}.flow-meta.xml"))
        if not matches:
            print(f"\n  ERROR: Retrieved XML not found. SFDX output:\n{result.stdout}")
            sys.exit(1)
        xml_path = matches[0]

    print(f"  Retrieved: {xml_path.name}")
    return xml_path


def add_flow(flow_name: str, category: str, org_alias: str, commit: bool):
    if category not in CATEGORIES:
        print(f"ERROR: category '{category}' must be one of: {', '.join(CATEGORIES)}")
        sys.exit(1)

    repo_path = REPO_LOCAL_PATH
    if not repo_path.exists():
        print(f"ERROR: Library repo not found at {repo_path}")
        print("Set FLOWVAULT_REPO_PATH to your local clone of the flow library repo.")
        sys.exit(1)

    flows_dir = repo_path / "flows" / category
    flows_dir.mkdir(parents=True, exist_ok=True)

    dest_xml = flows_dir / f"{flow_name}.flow-meta.xml"
    dest_json = flows_dir / f"{flow_name}.json"

    # Step 1: Retrieve from org
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        src_xml = retrieve_flow(flow_name, org_alias, tmp_path)

        # Step 2: Copy XML to library
        shutil.copy2(src_xml, dest_xml)
        print(f"  Copied XML  → {dest_xml.relative_to(repo_path)}")

    # Step 3: Parse XML → JSON
    data = flow_parser.parse_flow_xml(dest_xml)
    data["flow_id"] = flow_name
    data["category"] = category
    dest_json.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"  Generated   → {dest_json.relative_to(repo_path)}")

    # Step 4: Git commit
    if commit:
        result = subprocess.run(
            ["git", "add",
             str(dest_xml.relative_to(repo_path)),
             str(dest_json.relative_to(repo_path))],
            cwd=str(repo_path),
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            print(f"  WARNING: git add failed: {result.stderr}")
        else:
            result = subprocess.run(
                ["git", "commit", "-m", f"feat: add {category}/{flow_name} flow"],
                cwd=str(repo_path),
                capture_output=True, text=True,
            )
            if result.returncode == 0:
                print(f"  Committed   → {category}/{flow_name}")
            else:
                print(f"  WARNING: git commit failed: {result.stderr}")

    print(f"\nDone. '{flow_name}' is now in the library under {category}.")
    print("Click 'Refresh Library' in FlowVault (or restart the server) to see it.")


def main():
    parser = argparse.ArgumentParser(description="Add a Salesforce Flow to the FlowVault library.")
    parser.add_argument("--flow", required=True, help="Flow API name (e.g. LeadAssignment)")
    parser.add_argument("--category", required=True, choices=CATEGORIES,
                        help=f"Library category: {', '.join(CATEGORIES)}")
    parser.add_argument("--org", required=True, help="SFDX org alias to retrieve from")
    parser.add_argument("--no-commit", action="store_true",
                        help="Skip git commit (just copy files)")
    args = parser.parse_args()

    print(f"\nAdding flow '{args.flow}' from org '{args.org}' → category '{args.category}'")
    add_flow(
        flow_name=args.flow,
        category=args.category,
        org_alias=args.org,
        commit=not args.no_commit,
    )


if __name__ == "__main__":
    main()
