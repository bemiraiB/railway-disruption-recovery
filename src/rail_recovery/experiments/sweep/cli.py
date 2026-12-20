"""Command line for the fixed-policy budget sweep (``rail-recovery-sweep``).

Purpose:
    Parse arguments, apply overrides to a sweep config, run the sweep and
    print the summary table.

Inputs:
    ``--config`` (required), and optional ``--output``, ``--workers``,
    ``--num-scenarios``, ``--group-sizes``, ``--orders``, ``--budgets`` and
    ``--no-plot``.

Outputs:
    The sweep's output files (see :mod:`rail_recovery.experiments.sweep.runner`)
    and the summary printed to stdout; exit code 0 on success.

Example:
    rail-recovery-sweep --config configs/sweeps/baseline.yaml --workers 6
    python scripts/run_baseline_sweep.py --config configs/sweeps/smoke.yaml --no-plot
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import pandas as pd

from rail_recovery.core.domain import ReplanOrder
from rail_recovery.experiments.sweep.config import load_sweep_config
from rail_recovery.experiments.sweep.runner import run_sweep


def build_argument_parser() -> argparse.ArgumentParser:
    """Command-line interface of the sweep."""
    parser = argparse.ArgumentParser(
        description="Sweep fixed repair-group sizes, replanning orders and time budgets."
    )
    parser.add_argument("--config", type=Path, required=True, help="sweep config YAML file")
    parser.add_argument("--output", type=Path, help="output directory (default: results/<name>)")
    parser.add_argument("--workers", type=int, help="parallel worker processes")
    parser.add_argument("--num-scenarios", type=int, help="override the number of scenarios")
    parser.add_argument("--group-sizes", type=int, nargs="+", help="override the group sizes")
    parser.add_argument("--orders", nargs="+", help="override the replanning orders")
    parser.add_argument(
        "--budgets", type=float, nargs="+", help="override the time budgets (seconds)"
    )
    parser.add_argument("--no-plot", action="store_true", help="skip the figure")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point of ``rail-recovery-sweep``."""
    args = build_argument_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")

    config = load_sweep_config(args.config)
    overrides: dict[str, Any] = {}
    if args.workers is not None:
        overrides["workers"] = args.workers
    if args.num_scenarios is not None:
        overrides["num_scenarios"] = args.num_scenarios
    if args.group_sizes:
        overrides["group_sizes"] = tuple(args.group_sizes)
    if args.orders:
        overrides["replan_orders"] = tuple(ReplanOrder(order) for order in args.orders)
    if args.budgets:
        overrides["time_budgets_seconds"] = tuple(args.budgets)
    config = replace(config, **overrides)

    output = args.output or Path("results") / args.config.stem
    summary = run_sweep(config, output, plot=not args.no_plot)
    with pd.option_context("display.width", 120, "display.max_columns", 20):
        print(summary.to_string(index=False, float_format=lambda value: f"{value:.2f}"))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
