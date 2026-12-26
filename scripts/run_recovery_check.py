"""Compare safe-mix with its rivals after breakdowns.

Purpose:
    Script entry point for ``rail_recovery.experiments.recovery.cli``.

Inputs:
    The command-line arguments of that module.

Outputs:
    Timetables, ``runs.csv``, ``summary.csv`` and ``comparisons.csv``.

Example:
    python scripts/run_recovery_check.py prepare --output results/recovery \
        --scenarios configs/scenarios/large_400_polished.yaml --seeds 8700 8729 --cpus 0 1 2 3
"""

import sys

from rail_recovery.experiments.recovery.cli import main

if __name__ == "__main__":
    sys.exit(main())
