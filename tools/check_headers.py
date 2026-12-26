"""Fail when a source file lacks the standard documentation header.

Purpose:
    Enforce the project rule that every Python and C++ file opens with a header
    that states its purpose, inputs, outputs and an example, so a reader can
    understand a file without reading its body.

Inputs:
    Optional file paths on the command line (as pre-commit passes them). With
    no paths, every tracked ``.py``, ``.pyi``, ``.cpp`` and ``.hpp`` file is
    checked, except vendored code and code kept exactly as it ran.

Outputs:
    One line per file and missing section on stderr and exit code 1, or exit
    code 0 when every header is complete.

Example:
    python tools/check_headers.py
    python tools/check_headers.py src/rail_recovery/core/features.py
"""

from __future__ import annotations

import argparse
import ast
import subprocess
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path

REQUIRED_SECTIONS = ("Purpose:", "Inputs:", "Outputs:", "Example:")
PYTHON_SUFFIXES = frozenset({".py", ".pyi"})
CPP_SUFFIXES = frozenset({".cpp", ".hpp", ".h"})
#: Vendored code, and code kept exactly as it ran (ADR-0013).
EXEMPT_PREFIXES = ("third_party/", "research/", "solvers/displib/")
#: Package markers that only re-export names carry a short docstring instead.
EXEMPT_NAMES = frozenset({"__init__.py", "conftest.py"})


def python_header(path: Path) -> str:
    """Return the module docstring of a Python file, or an empty string."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    return ast.get_docstring(tree) or ""


def cpp_header(path: Path) -> str:
    """Return the leading ``//`` comment block of a C++ file."""
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("//"):
            lines.append(stripped[2:].strip())
        elif stripped:
            break
    return "\n".join(lines)


def missing_sections(path: Path) -> list[str]:
    """Return the required header sections that ``path`` does not contain."""
    if path.suffix in PYTHON_SUFFIXES:
        header = python_header(path)
    elif path.suffix in CPP_SUFFIXES:
        header = cpp_header(path)
    else:
        return []
    return [section for section in REQUIRED_SECTIONS if section not in header]


def is_checked(path: str) -> bool:
    """Return True when the header rule applies to ``path``."""
    posix = Path(path).as_posix()
    if posix.startswith(EXEMPT_PREFIXES) or Path(path).name in EXEMPT_NAMES:
        return False
    return Path(path).suffix in PYTHON_SUFFIXES | CPP_SUFFIXES


def tracked_files() -> list[str]:
    """List the files git tracks in the current repository."""
    output = subprocess.run(["git", "ls-files"], check=True, capture_output=True, text=True).stdout
    return [line for line in output.splitlines() if line]


def find_problems(paths: Iterable[str]) -> list[tuple[str, str]]:
    """Return ``(path, section)`` for every missing header section."""
    problems = []
    for raw in paths:
        if not is_checked(raw) or not Path(raw).is_file():
            continue
        for section in missing_sections(Path(raw)):
            problems.append((Path(raw).as_posix(), section))
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    """Run the check and return the process exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*", help="files to check (default: all tracked files)")
    args = parser.parse_args(argv)

    problems = find_problems(args.paths or tracked_files())
    for path, section in problems:
        print(f"{path}: header is missing '{section}'", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
