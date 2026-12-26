"""Write the page that lists every automated test with its result.

Purpose:
    Keep ``docs/reference/automated-tests.md`` true: names, purposes and results
    come from the test files and from a test run, not from memory.

Inputs:
    One or more JUnit XML files written by pytest (``--junitxml``), and the date
    and machine of the run. The purpose of a file is read from its header.

Outputs:
    The Markdown page at ``--output``; exit code 1 when a test did not pass, so a
    page with failures is noticed.

Example:
    pytest --junitxml=junit.xml
    python tools/write_test_catalogue.py junit.xml --run "26 December 2026, Windows 11"
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path

DEFAULT_OUTPUT = Path("docs/reference/automated-tests.md")

Results = dict[str, dict[str, Counter[str]]]

INTRO = """# Automated tests

Every automated test of the Python package and its C++ core, with the result of the run of
{run}: **{passed} of {total} passed**. A test that runs with several inputs counts once per
input. The page is written by `tools/write_test_catalogue.py`; don't edit it by hand.

The [DISPLIB solver](../design/displib-solver.md#checks) has 12 more tests of its own, run by CI.
Experiments, which compare methods, are in the [register](../results/index.md).
"""


def outcome(case: ET.Element) -> str:
    """Return ``passed``, ``failed`` or ``skipped`` for one test case."""
    if case.find("failure") is not None or case.find("error") is not None:
        return "failed"
    return "skipped" if case.find("skipped") is not None else "passed"


def read_results(paths: Sequence[Path]) -> Results:
    """Count the outcomes per test file and test name."""
    results: Results = defaultdict(lambda: defaultdict(Counter))
    for path in paths:
        for case in ET.parse(path).getroot().iter("testcase"):
            file = case.get("classname", "").replace(".", "/") + ".py"
            name = case.get("name", "").split("[")[0]
            results[file][name][outcome(case)] += 1
    return results


def purpose(path: Path) -> str:
    """Return the Purpose section of a test file's header as one line."""
    header = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))) or ""
    match = re.search(r"Purpose:\s*(.*?)(?:\n\s*\n|\Z)", header, re.DOTALL)
    text = match.group(1) if match else header.splitlines()[0]
    return " ".join(text.split()).replace("``", "`")


def render(results: Results, run: str, root: Path) -> str:
    """Return the whole page as Markdown."""
    total: Counter[str] = Counter()
    sections = []
    for file in sorted(results):
        lines = [f"## `{file}`", "", purpose(root / file), "", "| Test | Result |", "|---|---|"]
        for name, counts in results[file].items():
            total.update(counts)
            shown = ", ".join(f"{count} {word}" for word, count in sorted(counts.items()))
            lines.append(f"| {name.removeprefix('test_').replace('_', ' ')} | {shown} |")
        sections.append("\n".join(lines))
    intro = INTRO.format(run=run, passed=total["passed"], total=sum(total.values()))
    return intro + "\n" + "\n\n".join(sections) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    """Write the page and return the process exit code."""
    parser = argparse.ArgumentParser(description="Write the catalogue of automated tests.")
    parser.add_argument("junit", nargs="+", type=Path)
    parser.add_argument("--run", required=True, help="date and machine of the test run")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    results = read_results(args.junit)
    page = render(results, args.run, Path.cwd())
    args.output.write_text(page, encoding="utf-8", newline="\n")
    return 1 if any(c["failed"] for tests in results.values() for c in tests.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
