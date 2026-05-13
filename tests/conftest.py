from pathlib import Path
import pytest

SAMPLE_XML_PATH = Path(__file__).parent.parent / "sample_flows" / "flows" / "Lead" / "LeadAssignment.flow-meta.xml"

@pytest.fixture
def sample_xml_path():
    return SAMPLE_XML_PATH

@pytest.fixture
def sample_xml_str(sample_xml_path):
    return sample_xml_path.read_text(encoding="utf-8")
