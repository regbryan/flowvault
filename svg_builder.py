"""
Generate an SVG diagram from a list of flow nodes and connectors.
Nodes come with locationX/Y from the XML — we normalize them to fit
within a fixed viewport.
"""

NODE_W = 160   # node box width
NODE_H = 48    # node box height
PAD = 40       # padding around the diagram
SVG_W = 900
SVG_H = 600

# Color per node type
TYPE_COLORS = {
    "Start": "#0070d2",
    "Decisions": "#f4bc25",
    "RecordUpdates": "#4bca81",
    "RecordCreates": "#4bca81",
    "RecordDeletes": "#e74c3c",
    "RecordLookups": "#9b59b6",
    "ActionCalls": "#e67e22",
    "Screens": "#1abc9c",
    "Assignments": "#95a5a6",
    "Loops": "#3498db",
    "Subflows": "#8e44ad",
}
DEFAULT_COLOR = "#7f8c8d"


def _scale_positions(nodes: list) -> list:
    """Normalize node x/y from XML coordinates to fit within SVG_W x SVG_H."""
    if not nodes:
        return nodes
    xs = [n["x"] for n in nodes]
    ys = [n["y"] for n in nodes]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    x_range = max(max_x - min_x, 1)
    y_range = max(max_y - min_y, 1)
    usable_w = SVG_W - 2 * PAD - NODE_W
    usable_h = SVG_H - 2 * PAD - NODE_H

    scaled = []
    for n in nodes:
        sx = PAD + ((n["x"] - min_x) / x_range) * usable_w
        sy = PAD + ((n["y"] - min_y) / y_range) * usable_h
        scaled.append({**n, "sx": round(sx), "sy": round(sy)})
    return scaled


def build_svg(nodes: list, connectors: list) -> str:
    scaled = _scale_positions(nodes)
    pos = {n["name"]: (n["sx"], n["sy"]) for n in scaled}

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{SVG_W}" height="{SVG_H}" '
        f'viewBox="0 0 {SVG_W} {SVG_H}" style="background:#f8f9fa;border-radius:8px">',
        '<defs><marker id="arrow" markerWidth="10" markerHeight="7" '
        'refX="9" refY="3.5" orient="auto">'
        '<polygon points="0 0, 10 3.5, 0 7" fill="#adb5bd"/>'
        '</marker></defs>',
    ]

    # Draw connectors first (behind nodes)
    for conn in connectors:
        src = pos.get(conn["from"])
        dst = pos.get(conn["to"])
        if not src or not dst:
            continue
        x1 = src[0] + NODE_W // 2
        y1 = src[1] + NODE_H
        x2 = dst[0] + NODE_W // 2
        y2 = dst[1]
        label = conn.get("label", "")
        mid_x = (x1 + x2) // 2
        mid_y = (y1 + y2) // 2
        parts.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'stroke="#adb5bd" stroke-width="2" marker-end="url(#arrow)"/>'
        )
        if label:
            parts.append(
                f'<text x="{mid_x}" y="{mid_y - 4}" text-anchor="middle" '
                f'font-size="11" fill="#6c757d">{label}</text>'
            )

    # Draw nodes
    for n in scaled:
        x, y = n["sx"], n["sy"]
        color = TYPE_COLORS.get(n["type"], DEFAULT_COLOR)
        label = n["label"][:22] + "…" if len(n["label"]) > 22 else n["label"]
        parts.append(
            f'<rect x="{x}" y="{y}" width="{NODE_W}" height="{NODE_H}" '
            f'rx="6" fill="{color}" stroke="white" stroke-width="1.5"/>'
        )
        parts.append(
            f'<text x="{x + NODE_W//2}" y="{y + NODE_H//2 + 5}" '
            f'text-anchor="middle" font-size="13" font-family="sans-serif" '
            f'fill="white" font-weight="500">{label}</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts)
