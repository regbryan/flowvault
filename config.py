import os
from pathlib import Path

# GitHub repo URL for the flow library (set via env var or edit directly)
REPO_URL = os.environ.get("FLOWVAULT_REPO_URL", "https://github.com/regbryan/flowvault-library.git")

# Where to clone the repo locally (relative to main.py)
BASE_DIR = Path(__file__).parent
REPO_LOCAL_PATH = Path(os.environ.get("FLOWVAULT_REPO_PATH", str(BASE_DIR / "flow_library")))

CATEGORIES = ["Lead", "Opportunity", "Case", "Account", "Other"]

HISTORY_FILE = BASE_DIR / "deploy_history.json"

# Salesforce Flow XML namespace
SF_NS = "http://soap.sforce.com/2006/04/metadata"
