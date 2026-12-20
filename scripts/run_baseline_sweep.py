"""Run the fixed-policy budget sweep and write the results table and figure.

Purpose:
    Keep the original script entry point; it calls the same code as the
    ``rail-recovery-sweep`` command.

Inputs:
    The sweep command-line arguments (see ``rail_recovery.experiments.sweep.cli``).

Outputs:
    The sweep's result files and a printed summary.

Example:
    python scripts/run_baseline_sweep.py --config configs/sweeps/baseline.yaml --workers 4
"""

import sys

from rail_recovery.experiments.sweep.cli import main

if __name__ == "__main__":
    sys.exit(main())
