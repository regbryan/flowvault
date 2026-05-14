"""
Parse a Salesforce Flow .flow-meta.xml file into a structured dict.

Salesforce Flow XML uses the namespace:
  http://soap.sforce.com/2006/04/metadata
All element lookups must include this namespace prefix.
"""
import xml.etree.ElementTree as ET
from defusedxml.ElementTree import parse as _safe_parse
from pathlib import Path

NS = "http://soap.sforce.com/2006/04/metadata"

# Node element tags in Flow XML (each represents a flow node type)
NODE_TAGS = [
    "start", "recordCreates", "recordUpdates", "recordDeletes", "recordLookups",
    "decisions", "loops", "subflows", "actionCalls", "screens",
    "assignments", "waits", "customErrors",
]


def _tag(name: str) -> str:
    return f"{{{NS}}}{name}"


def _text(el, tag: str, default: str = "") -> str:
    child = el.find(_tag(tag))
    return child.text.strip() if child is not None and child.text else default


def _bool(el, tag: str) -> bool:
    return _text(el, tag).lower() == "true"


def parse_flow_xml(path: Path) -> dict:
    # Use defusedxml: blocks XXE / billion-laughs / external entity expansion
    # since flow XML can come from external Salesforce orgs via /retrieve.
    tree = _safe_parse(path)
    root = tree.getroot()

    # --- Top-level metadata ---
    label = _text(root, "label")
    api_version = _text(root, "apiVersion")
    process_type = _text(root, "processType")

    # Trigger info lives inside <start>
    start_el = root.find(_tag("start"))
    trigger_object = ""
    trigger_type = ""
    start_x, start_y = 50, 50
    start_connector = None
    if start_el is not None:
        trigger_object = _text(start_el, "object")
        trigger_type = _text(start_el, "triggerType")
        start_x = int(_text(start_el, "locationX") or 50)
        start_y = int(_text(start_el, "locationY") or 50)
        conn_el = start_el.find(_tag("connector"))
        if conn_el is not None:
            start_connector = _text(conn_el, "targetReference")

    # --- Variables ---
    variables = []
    for el in root.findall(_tag("variables")):
        variables.append({
            "name": _text(el, "name"),
            "data_type": _text(el, "dataType"),
            "is_collection": _bool(el, "isCollection"),
            "is_input": _bool(el, "isInput"),
            "is_output": _bool(el, "isOutput"),
            "description": _text(el, "description"),
        })

    # --- Formulas ---
    formulas = []
    for el in root.findall(_tag("formulas")):
        formulas.append({
            "name": _text(el, "name"),
            "data_type": _text(el, "dataType"),
            "expression": _text(el, "expression"),
        })

    # --- Constants ---
    constants = []
    for el in root.findall(_tag("constants")):
        value_el = el.find(_tag("value"))
        value = ""
        if value_el is not None:
            for vtype in ("stringValue", "numberValue", "booleanValue"):
                v = value_el.find(_tag(vtype))
                if v is not None and v.text:
                    value = v.text.strip()
                    break
        constants.append({
            "name": _text(el, "name"),
            "data_type": _text(el, "dataType"),
            "value": value,
        })

    # --- Nodes and connectors ---
    nodes = []
    connectors = []

    # Start node
    nodes.append({
        "name": "start",
        "type": "Start",
        "label": "Start",
        "x": start_x,
        "y": start_y,
    })
    if start_connector:
        connectors.append({"from": "start", "to": start_connector, "label": ""})

    for tag in NODE_TAGS:
        if tag == "start":
            continue
        for el in root.findall(_tag(tag)):
            name = _text(el, "name")
            if not name:
                continue
            x = int(_text(el, "locationX") or 0)
            y = int(_text(el, "locationY") or 0)
            node_label = _text(el, "label") or name
            node_type = tag[0].upper() + tag[1:]

            nodes.append({"name": name, "type": node_type, "label": node_label, "x": x, "y": y})

            # Simple connector
            conn_el = el.find(_tag("connector"))
            if conn_el is not None:
                target = _text(conn_el, "targetReference")
                if target:
                    connectors.append({"from": name, "to": target, "label": ""})

            # Decision rules (branches)
            for rule in el.findall(_tag("rules")):
                rule_conn = rule.find(_tag("connector"))
                rule_label = _text(rule, "label")
                if rule_conn is not None:
                    target = _text(rule_conn, "targetReference")
                    if target:
                        connectors.append({"from": name, "to": target, "label": rule_label})

    return {
        "label": label,
        "api_version": api_version,
        "process_type": process_type,
        "trigger_object": trigger_object,
        "trigger_type": trigger_type,
        "variables": variables,
        "formulas": formulas,
        "constants": constants,
        "nodes": nodes,
        "connectors": connectors,
    }
