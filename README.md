# FlowVault

A library + roundtrip editor for Salesforce Flows. Maintain a curated repo of working `.flow-meta.xml` files, deploy them into any connected org, and pull existing flows back out for inspection and modification.

Because hand-authoring Flow XML from scratch is brittle and slow, FlowVault solves the problem two ways:
1. **Library** — keep a versioned repo of proven flows and deploy them on demand.
2. **Roundtrip** — retrieve an existing flow from an org, parse it into a structured view (nodes, connectors, variables, decision branches), modify the XML, push it back.

## Features

- **Flow Library:** GitHub-backed repo of `.flow-meta.xml` files organized by category (Lead, Opportunity, Case, Account, Other)
- **SVG Visualizer:** Renders any flow as a node-and-connector diagram from its XML
- **Org Roundtrip:** Pull a flow from a connected org, inspect it, modify it, deploy it back
- **Multi-Org Deploy:** Push any flow to any SFDX-connected org with a single API call
- **Deploy History:** Every deploy is logged with timestamp, org, and result
- **Async Jobs:** Long-running CLI calls run in a background thread; clients poll a job ID

## Setup

### 1. Install the Salesforce CLI

FlowVault shells out to `sf` for deploy and retrieve. Install from https://developer.salesforce.com/tools/salesforcecli.

Authenticate at least one org:
```bash
sf org login web --alias client-acme
```

### 2. Configure environment

Optional env vars (all have defaults):
```
FLOWVAULT_REPO_URL    GitHub URL of your flow library
FLOWVAULT_REPO_PATH   Local library path (skips clone if it already exists and is non-empty)
```

**Local-only mode (no GitHub remote required):** Point `FLOWVAULT_REPO_PATH` at any directory laid out as `flows/<Category>/<FlowName>.flow-meta.xml` and FlowVault will serve from it directly — no clone, no remote. Useful for demos, local development, or air-gapped use:

```bash
FLOWVAULT_REPO_PATH=./sample_flows uvicorn main:app --reload --port 8000
```

`/refresh` will return an error in this mode (no remote to pull from); everything else works.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the server

```bash
uvicorn main:app --reload --port 8000
```

Open: http://localhost:8000

## Usage

### Deploying from the library

1. Browse flows by category at `/`
2. Pick a flow → review the SVG diagram and XML
3. Select a target org → click **Deploy**
4. Poll the returned `job_id` until status is `success` or `error`

### Roundtrip editing (retrieve → modify → redeploy)

1. **Retrieve** a flow from an org:
   ```
   POST /retrieve
   { "flow_api_name": "Lead_Assignment", "org_alias": "client-acme" }
   ```
2. **Poll** until done:
   ```
   GET /retrieve/{job_id}
   ```
3. **Inspect** the parsed structure + SVG:
   ```
   GET /retrieved/Lead_Assignment
   ```
4. **Edit** the XML on disk at `retrieved_flows/force-app/main/default/flows/Lead_Assignment.flow-meta.xml`
5. **Redeploy** to any org:
   ```
   POST /retrieved/Lead_Assignment/deploy
   { "org_alias": "client-acme" }
   ```

## API Reference

### Library

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/flows?category=Lead` | List flows in the library |
| GET | `/flows/{category}/{flow_id}` | Parsed flow detail + SVG |
| GET | `/flows/{category}/{flow_id}/xml` | Raw `.flow-meta.xml` download |
| POST | `/flows/{category}/{flow_id}/deploy` | Deploy library flow to an org |
| POST | `/refresh` | Pull latest from GitHub repo |

### Retrieve (Org → Local)

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/retrieve` | Start an async retrieve (`flow_api_name`, `org_alias`) |
| GET | `/retrieve/{job_id}` | Poll retrieve status |
| GET | `/retrieved` | List flows pulled into the workspace |
| GET | `/retrieved/{flow}` | Parsed structure + SVG of a retrieved flow |
| GET | `/retrieved/{flow}/xml` | Download retrieved XML |
| POST | `/retrieved/{flow}/deploy` | Push retrieved flow (after edits) to any org |

### Deploy & Orgs

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/deploy/{job_id}` | Poll deploy status |
| GET | `/orgs` | List SFDX-connected orgs |

## Running Tests

```bash
pytest -q
```

## Architecture

```
main.py             FastAPI app, all routes
config.py           Env vars, paths, namespace constants
repo.py             Git clone/pull of the flow library
flow_store.py       Index + lookup of library .flow-meta.xml files
flow_parser.py      Parse Flow XML → nodes, connectors, variables, formulas
svg_builder.py      Render parsed flow as an SVG diagram
deploy.py           Async `sf project deploy start` runner + job tracker
retrieve.py         Async `sf project retrieve start` runner + workspace bootstrap
orgs.py             Wraps `sf org list --json`
```

### Roundtrip data flow

```
Org ──(sf retrieve)──> retrieved_flows/force-app/main/default/flows/*.flow-meta.xml
                                            │
                                            ├─► flow_parser ─► JSON structure
                                            │                  ├─ nodes
                                            │                  ├─ connectors (incl. decision branches)
                                            │                  ├─ variables, formulas, constants
                                            │                  └─ trigger object + type
                                            │
                                            ├─► svg_builder ─► SVG diagram
                                            │
                                            ├─► (edit XML on disk)
                                            │
                                            └─► deploy ──(sf deploy)──> Org
```

### Workspace layout (retrieve target)

On first retrieve, FlowVault bootstraps a minimal SFDX project at `retrieved_flows/` so the `sf` CLI has somewhere valid to write:

```
retrieved_flows/
├── sfdx-project.json          (auto-created, sourceApiVersion 61.0)
└── force-app/main/default/flows/
    └── <FlowApiName>.flow-meta.xml
```

This directory is intentionally separate from the library (`flow_library/`) — retrieved flows are scratch space, not curated assets. Promote a retrieved flow into the library by copying it into the cloned repo and committing.
