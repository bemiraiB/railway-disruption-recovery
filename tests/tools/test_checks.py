"""Tests of the repository guardrail tools (file length and file headers).

Purpose:
    Check that both tools flag violations, accept compliant files, honour
    their exemptions, and pass on the repository itself.

Inputs:
    Temporary files and the git-tracked files of this repository.

Outputs:
    Test pass or fail.

Example:
    pytest tests/tools/test_checks.py
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


length = _load("check_file_length")
headers = _load("check_headers")

GOOD_HEADER = (
    '"""Thing.\n\nPurpose:\n    x\n\nInputs:\n    x\n\nOutputs:\n    x\n\nExample:\n    x\n"""\n'
)


def test_length_flags_long_files(tmp_path):
    long_file = tmp_path / "long.py"
    long_file.write_text("x = 1\n" * 301)
    short_file = tmp_path / "short.py"
    short_file.write_text("x = 1\n" * 300)
    found = length.find_violations([str(long_file), str(short_file)], 300)
    assert [lines for _, lines in found] == [301]


def test_length_scope_and_exemptions():
    assert length.is_checked("src/rail_recovery/core/actions.py")
    assert length.is_checked("docs/adr/0001-record-architecture-decisions.md")
    assert not length.is_checked("README.md")
    assert not length.is_checked("requirements.txt")
    assert not length.is_checked("third_party/MAPF-LNS2/src/LNS.cpp")


def test_headers_flag_missing_sections(tmp_path):
    bare = tmp_path / "bare.py"
    bare.write_text('"""Only a summary."""\n')
    good = tmp_path / "good.py"
    good.write_text(GOOD_HEADER)
    cpp = tmp_path / "good.cpp"
    cpp.write_text("// Purpose: a\n// Inputs: b\n// Outputs: c\n// Example: d\nint x;\n")
    problems = headers.find_problems([str(bare), str(good), str(cpp)])
    assert {section for _, section in problems} == set(headers.REQUIRED_SECTIONS)
    assert all(path.endswith("bare.py") for path, _ in problems)


def test_headers_exempt_package_markers():
    assert not headers.is_checked("src/rail_recovery/__init__.py")
    assert not headers.is_checked("tests/conftest.py")
    assert headers.is_checked("cpp/src/lns_session.cpp")


def test_code_kept_as_it_ran_is_exempt():
    for path in ("research/2026-12-23-train-order/an.py", "solvers/displib/cpp/lns.cpp"):
        assert not length.is_checked(path)
        assert not headers.is_checked(path)


def test_repository_passes_both_checks():
    cwd = os.getcwd()
    os.chdir(ROOT)
    try:
        assert length.main([]) == 0
        assert headers.main([]) == 0
    finally:
        os.chdir(cwd)
