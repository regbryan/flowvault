"""
Generate an SVG flowchart from parsed Salesforce Flow nodes + connectors.

Layout: top-down BFS layering. Each node gets a layer (depth from start),
and nodes in the same layer are spread horizontally and centered. Connectors
are smooth cubic-bezier curves. SVG dimensions auto-fit content — no more
fixed 900x600 viewport with stretched single-node flows.

The XML's locationX/Y are ignored: SF's canvas coords are not reliable for
a clean re-render, especially for tiny flows.
"""

from collections import deque

NODE_W = 180
NODE_H = 64
H_GAP = 50   # horizontal gap between sibling nodes in a layer
V_GAP = 50   # vertical gap between layers
PAD = 28     # outer padding

# Per-type visual style. Monochromatic — shape carries the meaning, not color.
# Start: dark pill (the only filled shape — visual entry point).
# Decisions: diamond. Everything else: rectangle.
TYPE_STYLE = {
    "Start":         {"shape": "pill"},
    "Decisions":     {"shape": "diamond"},
    "RecordUpdates": {"shape": "rect"},
    "RecordCreates": {"shape": "rect"},
    "RecordDeletes": {"shape": "rect"},
    "RecordLookups": {"shape": "rect"},
    "ActionCalls":   {"shape": "rect"},
    "Screens":       {"shape": "rect"},
    "Assignments":   {"shape": "rect"},
    "Loops":         {"shape": "rect"},
    "Subflows":      {"shape": "rect"},
}
DEFAULT_STYLE = {"shape": "rect"}

# Soft monochrome palette — light fills, low contrast.
START_FILL = "#e2e8f0"
START_STROKE = "#cbd5e1"
NODE_FILL = "#ffffff"
NODE_STROKE = "#e2e8f0"
NODE_TEXT = "#334155"
NODE_SUBTEXT = "#94a3b8"
CONNECTOR = "#cbd5e1"
CANVAS_BG = "#f8fafc"


def _layer_nodes(nodes: list, connectors: list) -> dict:
    """Assign each node a layer (depth) via BFS from root(s).

    Roots are nodes with no incoming edges; falls back to the first node
    if the graph has a cycle covering everything.
    """
    names = {n["name"] for n in nodes}
    out_edges: dict = {}
    in_edges: dict = {}
    for c in connectors:
        src, dst = c.get("from"), c.get("to")
        if src in names and dst in names:
            out_edges.setdefault(src, []).append(dst)
            in_edges.setdefault(dst, []).append(src)

    roots = [n["name"] for n in nodes if n["name"] not in in_edges]
    if not roots and nodes:
        roots = [nodes[0]["name"]]

    layers: dict = {r: 0 for r in roots}
    queue = deque(roots)
    while queue:
        name = queue.popleft()
        depth = layers[name]
        for child in out_edges.get(name, []):
            next_depth = depth + 1
            if child not in layers or layers[child] < next_depth:
                layers[child] = next_depth
                queue.append(child)

    # Orphans (unreachable from any root): place at the end
    if layers:
        tail = max(layers.values()) + 1
    else:
        tail = 0
    for n in nodes:
        if n["name"] not in layers:
            layers[n["name"]] = tail
    return layers


def _layout(nodes: list, connectors: list):
    """Return (positions_dict, svg_width, svg_height).

    positions_dict maps node name -> (x, y) for the top-left of the node box.
    """
    if not nodes:
        return {}, 360, 80

    layers = _layer_nodes(nodes, connectors)

    by_layer: dict = {}
    for n in nodes:
        by_layer.setdefault(layers[n["name"]], []).append(n)
    # Stable order within a layer: by name
    for lay in by_layer:
        by_layer[lay].sort(key=lambda n: n["name"])

    max_per_layer = max(len(v) for v in by_layer.values())
    width = max(
        PAD * 2 + max_per_layer * NODE_W + (max_per_layer - 1) * H_GAP,
        360,
    )
    n_layers = max(by_layer) + 1
    height = PAD * 2 + n_layers * NODE_H + (n_layers - 1) * V_GAP

    pos: dict = {}
    for layer_idx, items in by_layer.items():
        n = len(items)
        total_w = n * NODE_W + (n - 1) * H_GAP
        start_x = (width - total_w) / 2
        y = PAD + layer_idx * (NODE_H + V_GAP)
        for i, node in enumerate(items):
            x = start_x + i * (NODE_W + H_GAP)
            pos[node["name"]] = (round(x), round(y))
    return pos, width, height


def _node_shape(node: dict, x: float, y: float) -> str:
    """Render a single node's shape (no text)."""
    style = TYPE_STYLE.get(node["type"], DEFAULT_STYLE)
    shape = style["shape"]
    is_start = node["type"] == "Start"
    fill = START_FILL if is_start else NODE_FILL
    stroke = START_STROKE if is_start else NODE_STROKE
    common = f'fill="{fill}" stroke="{stroke}" stroke-width="1.25" filter="url(#node-shadow)"'
    if shape == "pill":
        rx = NODE_H // 2
        return (
            f'<rect x="{x}" y="{y}" width="{NODE_W}" height="{NODE_H}" '
            f'rx="{rx}" ry="{rx}" {common}/>'
        )
    if shape == "diamond":
        cx, cy = x + NODE_W / 2, y + NODE_H / 2
        pts = f"{cx},{y} {x + NODE_W},{cy} {cx},{y + NODE_H} {x},{cy}"
        return f'<polygon points="{pts}" {common}/>'
    return (
        f'<rect x="{x}" y="{y}" width="{NODE_W}" height="{NODE_H}" '
        f'rx="10" ry="10" {common}/>'
    )


def _truncate(label: str, limit: int = 22) -> str:
    return label if len(label) <= limit else label[: limit - 1] + "…"


def _escape_xml(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_svg(nodes: list, connectors: list) -> str:
    pos, width, height = _layout(nodes, connectors)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}" '
        f'style="background:{CANVAS_BG};border-radius:8px;font-family:Inter,Segoe UI,system-ui,sans-serif">',
        '<defs>'
        '<filter id="node-shadow" x="-20%" y="-20%" width="140%" height="140%">'
        '<feDropShadow dx="0" dy="1" stdDeviation="1.5" flood-color="#0f172a" '
        'flood-opacity="0.08"/>'
        '</filter>'
        '<marker id="arrow" markerWidth="10" markerHeight="10" '
        'refX="8" refY="5" orient="auto">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{CONNECTOR}"/>'
        '</marker>'
        '</defs>',
    ]

    # Edges first (so nodes paint on top of any clipping)
    for conn in connectors:
        src = pos.get(conn.get("from"))
        dst = pos.get(conn.get("to"))
        if not src or not dst:
            continue
        x1 = src[0] + NODE_W // 2
        y1 = src[1] + NODE_H
        x2 = dst[0] + NODE_W // 2
        y2 = dst[1]
        # Cubic bezier — vertical tangents at endpoints give a smooth S
        c1y = y1 + (y2 - y1) * 0.5
        c2y = y1 + (y2 - y1) * 0.5
        parts.append(
            f'<path d="M{x1},{y1} C{x1},{c1y} {x2},{c2y} {x2},{y2}" '
            f'fill="none" stroke="{CONNECTOR}" stroke-width="1.5" '
            f'marker-end="url(#arrow)"/>'
        )
        label = conn.get("label", "")
        if label:
            lx = (x1 + x2) // 2
            ly = (y1 + y2) // 2
            text = _escape_xml(label)
            pad_x = 6
            approx_w = max(36, len(label) * 6 + pad_x * 2)
            parts.append(
                f'<rect x="{lx - approx_w // 2}" y="{ly - 9}" '
                f'width="{approx_w}" height="18" rx="9" '
                f'fill="#ffffff" stroke="#e2e8f0"/>'
            )
            parts.append(
                f'<text x="{lx}" y="{ly + 4}" text-anchor="middle" '
                f'font-size="11" fill="{NODE_SUBTEXT}">{text}</text>'
            )

    # Nodes + labels
    for n in nodes:
        x, y = pos[n["name"]]
        text_color = NODE_TEXT
        subtitle_color = NODE_SUBTEXT
        subtitle_opacity = "1"
        parts.append(_node_shape(n, x, y))
        label = _escape_xml(_truncate(n.get("label") or n["name"]))
        parts.append(
            f'<text x="{x + NODE_W // 2}" y="{y + NODE_H // 2 - 2}" '
            f'text-anchor="middle" font-size="13" fill="{text_color}" '
            f'font-weight="600">{label}</text>'
        )
        type_text = _escape_xml(n["type"])
        parts.append(
            f'<text x="{x + NODE_W // 2}" y="{y + NODE_H // 2 + 14}" '
            f'text-anchor="middle" font-size="10" fill="{subtitle_color}" '
            f'font-weight="500" opacity="{subtitle_opacity}">{type_text}</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts)
