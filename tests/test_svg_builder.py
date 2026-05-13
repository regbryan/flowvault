import svg_builder


NODES = [
    {"name": "start", "type": "Start", "label": "Start", "x": 50, "y": 50},
    {"name": "AssignOwner", "type": "RecordUpdates", "label": "Assign Owner", "x": 250, "y": 50},
]
CONNECTORS = [
    {"from": "start", "to": "AssignOwner", "label": ""},
]


def test_build_svg_returns_string():
    result = svg_builder.build_svg(NODES, CONNECTORS)
    assert isinstance(result, str)


def test_build_svg_contains_svg_tag():
    result = svg_builder.build_svg(NODES, CONNECTORS)
    assert result.strip().startswith("<svg")


def test_build_svg_contains_node_labels():
    result = svg_builder.build_svg(NODES, CONNECTORS)
    assert "Start" in result
    assert "Assign Owner" in result


def test_build_svg_contains_connector_line():
    result = svg_builder.build_svg(NODES, CONNECTORS)
    assert "<line" in result or "<path" in result


def test_build_svg_empty_nodes():
    result = svg_builder.build_svg([], [])
    assert "<svg" in result
