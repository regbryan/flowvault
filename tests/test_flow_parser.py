import flow_parser


def test_parse_returns_label(sample_xml_path):
    result = flow_parser.parse_flow_xml(sample_xml_path)
    assert result["label"] == "Lead Assignment"


def test_parse_returns_api_version(sample_xml_path):
    result = flow_parser.parse_flow_xml(sample_xml_path)
    assert result["api_version"] == "59.0"


def test_parse_returns_process_type(sample_xml_path):
    result = flow_parser.parse_flow_xml(sample_xml_path)
    assert result["process_type"] == "AutoLaunchedFlow"


def test_parse_returns_trigger_object(sample_xml_path):
    result = flow_parser.parse_flow_xml(sample_xml_path)
    assert result["trigger_object"] == "Lead"


def test_parse_returns_trigger_type(sample_xml_path):
    result = flow_parser.parse_flow_xml(sample_xml_path)
    assert result["trigger_type"] == "RecordBeforeSave"


def test_parse_returns_variables(sample_xml_path):
    result = flow_parser.parse_flow_xml(sample_xml_path)
    assert len(result["variables"]) == 1
    var = result["variables"][0]
    assert var["name"] == "vLeadId"
    assert var["data_type"] == "String"
    assert var["is_input"] is True
    assert var["is_output"] is False
    assert var["description"] == "The Lead record Id"


def test_parse_returns_formulas(sample_xml_path):
    result = flow_parser.parse_flow_xml(sample_xml_path)
    assert len(result["formulas"]) == 1
    f = result["formulas"][0]
    assert f["name"] == "fOwnerQueue"
    assert f["data_type"] == "String"
    assert f["expression"] == '"00G000000000001"'


def test_parse_returns_constants(sample_xml_path):
    result = flow_parser.parse_flow_xml(sample_xml_path)
    assert len(result["constants"]) == 1
    c = result["constants"][0]
    assert c["name"] == "DEFAULT_REGION"
    assert c["data_type"] == "String"
    assert c["value"] == "West"


def test_parse_returns_nodes(sample_xml_path):
    result = flow_parser.parse_flow_xml(sample_xml_path)
    names = [n["name"] for n in result["nodes"]]
    assert "start" in names
    assert "AssignOwner" in names


def test_parse_returns_connectors(sample_xml_path):
    result = flow_parser.parse_flow_xml(sample_xml_path)
    assert len(result["connectors"]) >= 1
    conn = result["connectors"][0]
    assert "from" in conn
    assert "to" in conn
