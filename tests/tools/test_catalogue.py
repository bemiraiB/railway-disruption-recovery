"""Tests for the page that lists every automated test.

Purpose:
    Check that results are counted per test, that inputs of one test are added up, and that a
    failed test shows on the page and in the exit code.

Inputs:
    A small JUnit XML file and test file in a temporary folder.

Outputs:
    Pass or fail per property.

Example:
    pytest tests/tools/test_catalogue.py
"""

import importlib.util
from pathlib import Path

TOOL = Path(__file__).resolve().parents[2] / "tools" / "write_test_catalogue.py"
spec = importlib.util.spec_from_file_location("write_test_catalogue", TOOL)
catalogue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalogue)

JUNIT = """<testsuites><testsuite>
<testcase classname="tests.test_a" name="test_two_inputs[1]"/>
<testcase classname="tests.test_a" name="test_two_inputs[2]"/>
<testcase classname="tests.test_a" name="test_breaks"><failure/></testcase>
</testsuite></testsuites>"""


def test_page_counts_inputs_and_reports_failures(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text('"""A.\n\nPurpose:\n    Check\n    a.\n"""\n')
    (tmp_path / "junit.xml").write_text(JUNIT)
    code = catalogue.main(["junit.xml", "--run", "today", "--output", "page.md"])
    page = (tmp_path / "page.md").read_text()
    assert code == 1
    assert "2 of 3 passed" in page
    assert "Check a." in page
    assert "| two inputs | 2 passed |" in page
    assert "| breaks | 1 failed |" in page
