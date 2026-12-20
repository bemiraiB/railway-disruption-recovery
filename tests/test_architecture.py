"""Architecture tests: the package's layers only import downwards.

Purpose:
    Enforce ADR-0002. ``core`` is pure Python and NumPy and must not import
    adapters, experiments, Flatland or the C++ module; ``adapters`` must not
    import experiments. A violation fails CI with the offending import.

Inputs:
    The source tree under ``src/rail_recovery``.

Outputs:
    Test pass or fail.

Example:
    pytest tests/test_architecture.py
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1] / "src" / "rail_recovery"

FORBIDDEN = {
    "core": (
        "rail_recovery.adapters",
        "rail_recovery.experiments",
        "rail_recovery._lns_core",
        "flatland",
        "sklearn",
        "matplotlib",
        "pandas",
    ),
    "adapters": ("rail_recovery.experiments", "sklearn", "matplotlib"),
}


def _imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            module = node.module
            if node.level:  # relative imports stay inside their layer by convention
                continue
            names.append(module)
            if module == "rail_recovery":
                names.extend(f"rail_recovery.{alias.name}" for alias in node.names)
    return names


@pytest.mark.parametrize("layer", sorted(FORBIDDEN))
def test_layer_imports_only_downwards(layer):
    violations = []
    for path in sorted((PACKAGE / layer).rglob("*.py")):
        for name in _imports(path):
            if any(name == bad or name.startswith(bad + ".") for bad in FORBIDDEN[layer]):
                violations.append(f"{path.relative_to(PACKAGE)} imports {name}")
    assert not violations, "\n".join(violations)


def test_no_relative_imports():
    offenders = [
        str(path.relative_to(PACKAGE))
        for path in PACKAGE.rglob("*.py")
        if any(
            isinstance(node, ast.ImportFrom) and node.level
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        )
    ]
    assert not offenders
