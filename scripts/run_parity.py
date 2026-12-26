"""Run the parity check of our MAPF-LNS engine against the reference program.

Purpose:
    Script entry point for ``rail_recovery.experiments.parity.cli``.

Inputs:
    The parity command-line arguments (see that module).

Outputs:
    ``runs.csv``, ``curves.csv``, ``summary.csv``, ``checkpoints.csv`` and
    ``parity.png`` in the output folder, and a printed summary.

Example:
    python scripts/run_parity.py --config configs/parity/paper_maps.yaml \
        --out results/parity/paper_maps --workers 8
"""

import sys

from rail_recovery.experiments.parity.cli import main

if __name__ == "__main__":
    sys.exit(main())
