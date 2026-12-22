"""Command line of the parity check.

Purpose:
    Run the parity check from a config (or only re-analyse an earlier run)
    and print the per-map summary.

Inputs:
    ``--config`` (a ``configs/parity/*.yaml`` file), ``--out`` (output folder),
    optional ``--workers``, ``--margin`` and ``--analyse-only``.

Outputs:
    The files of :func:`run_parity` and :func:`analyse_parity`, and a printed table.

Example:
    python scripts/run_parity.py --config configs/parity/paper_maps.yaml \
        --out results/parity/paper_maps --workers 8
"""

from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

import yaml

from rail_recovery.experiments.parity.analysis import analyse_parity
from rail_recovery.experiments.parity.paper import compare_with_paper
from rail_recovery.experiments.parity.runner import load_parity_config, run_parity


def main(argv: list[str] | None = None) -> int:
    """Parse arguments, run and analyse; returns the process exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument(
        "--margin",
        type=float,
        default=0.05,
        help="relative equivalence margin for the final delay (default 0.05)",
    )
    parser.add_argument("--analyse-only", action="store_true")
    args = parser.parse_args(argv)

    config = load_parity_config(args.config)
    if args.workers is not None:
        config = replace(config, workers=args.workers)
    if not args.analyse_only:
        run_parity(config, args.out)
    summary = analyse_parity(args.out, config.time_budget_seconds, args.margin)
    columns = [
        "map",
        "agents",
        "matched_iterations",
        "reference_delay_matched",
        "ours_delay_matched",
        "delay_matched_rel_diff",
        "delay_matched_verdict",
        "reference_final_delay",
        "ours_final_delay",
        "final_delay_verdict",
    ]
    print(summary[columns].to_string(index=False))
    rows = yaml.safe_load(args.config.read_text(encoding="utf-8"))["maps"]
    if any("paper" in row for row in rows):
        for line in compare_with_paper(args.out, rows):
            print(line)
    return 0
