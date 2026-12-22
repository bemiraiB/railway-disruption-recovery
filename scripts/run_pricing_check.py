"""Compare adaptive resource pricing (MAPF-ARP) with MAPF-LNS on trains.

Purpose:
    Script entry point for ``rail_recovery.experiments.pricing.cli``.

Inputs:
    The command-line arguments of that module.

Outputs:
    Repair problems, ``runs.csv``, ``summary.csv`` and ``comparisons.csv``.

Example:
    python scripts/run_pricing_check.py prepare --output results/pricing \
        --scenarios configs/scenarios/large_400_polished.yaml --seeds 8300 8319 --cpus 0 1 2 3
"""

import sys

from rail_recovery.experiments.pricing.cli import main

if __name__ == "__main__":
    sys.exit(main())
