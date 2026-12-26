"""Fail when a tracked source or docs file is longer than the line limit.

Purpose:
    Enforce the project rule that no source file or documentation page exceeds
    300 lines, so every file stays small enough to read in one sitting.

Inputs:
    Optional file paths on the command line (as pre-commit passes them). With
    no paths, every file tracked by git is checked. ``--max-lines`` changes the
    limit.

Outputs:
    One line per offending file on stderr and exit code 1, or exit code 0 when
    every checked file is within the limit.

Example:
    python tools/check_file_length.py
    python tools/check_file_length.py --max-lines 300 src/rail_recovery/core/actions.py
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path, PurePosixPath

DEFAULT_MAX_LINES = 300

#: Extensions that count as source code or configuration.
CHECKED_SUFFIXES = frozenset({".py", ".pyi", ".cpp", ".hpp", ".h", ".yaml", ".yml", ".toml"})

#: Generated files that are exempt from the limit.
EXEMPT_FILES = frozenset(
    {"requirements.txt", "requirements/docs.txt", "docs/reference/automated-tests.md"}
)

#: Folders whose files are never checked: vendored, generated, or kept exactly as they ran
#: (ADR-0013).
EXEMPT_PREFIXES = (
    "third_party/",
    "results/",
    "experiments/runs/",
    "research/",
    "solvers/displib/",
)


def is_checked(path: str) -> bool:
    """Return True when ``path`` (relative, POSIX style) falls under the rule."""
    posix = PurePosixPath(path)
    text = posix.as_posix()
    if text in EXEMPT_FILES or text.startswith(EXEMPT_PREFIXES):
        return False
    if posix.suffix in CHECKED_SUFFIXES:
        return True
    return posix.suffix == ".md" and text.startswith("docs/")


def count_lines(path: Path) -> int:
    """Count the lines of a text file (a final line without newline counts)."""
    with path.open("rb") as handle:
        return sum(1 for _ in handle)


def tracked_files() -> list[str]:
    """List the files git tracks in the current repository."""
    output = subprocess.run(["git", "ls-files"], check=True, capture_output=True, text=True).stdout
    return [line for line in output.splitlines() if line]


def find_violations(paths: Iterable[str], max_lines: int) -> list[tuple[str, int]]:
    """Return ``(path, line_count)`` for every checked file above ``max_lines``."""
    violations = []
    for raw in paths:
        path = PurePosixPath(Path(raw).as_posix())
        if not is_checked(path.as_posix()) or not Path(raw).is_file():
            continue
        lines = count_lines(Path(raw))
        if lines > max_lines:
            violations.append((path.as_posix(), lines))
    return violations


def main(argv: Sequence[str] | None = None) -> int:
    """Run the check and return the process exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="*", help="files to check (default: all tracked files)")
    parser.add_argument("--max-lines", type=int, default=DEFAULT_MAX_LINES)
    args = parser.parse_args(argv)

    paths = args.paths or tracked_files()
    violations = find_violations(paths, args.max_lines)
    for path, lines in violations:
        print(f"{path}: {lines} lines (limit {args.max_lines}); split it.", file=sys.stderr)
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
