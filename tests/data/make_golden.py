"""Regenerate ``tests/data/golden.json`` from the current code.

Purpose:
    Record the exact behaviour of the solver and scenario generator before a
    refactor, so ``tests/test_golden.py`` can prove the refactor changed
    nothing. Only rerun this on purpose, when behaviour is meant to change.

Inputs:
    None; run from the repository root with the package installed.

Outputs:
    Overwrites ``tests/data/golden.json``.

Example:
    python -m tests.data.make_golden
"""

import json

from tests.golden_cases import GOLDEN_FILE, scenario_digests, solver_digests


def main() -> None:
    """Compute all digests and write the golden file."""
    data = {"solver": solver_digests(), "scenarios": scenario_digests()}
    GOLDEN_FILE.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {GOLDEN_FILE}")


if __name__ == "__main__":
    main()
