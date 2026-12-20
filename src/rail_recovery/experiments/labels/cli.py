"""Command line for label generation: ``rail-recovery labels``.

Purpose:
    Load a label config, apply command-line overrides (workers, number of
    scenarios, budgets) and run the label pipeline.

Inputs:
    ``--config`` (a ``configs/labels/*.yaml`` file), ``--output`` and
    optional overrides.

Outputs:
    The label run's files in the output directory; exit code 0.

Example:
    rail-recovery labels --config configs/labels/train.yaml --output results/labels
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from rail_recovery.experiments.labels.config import load_label_config
from rail_recovery.experiments.labels.runner import run_labels


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """Options of the label command."""
    parser.add_argument("--config", type=Path, required=True, help="label config YAML file")
    parser.add_argument("--output", type=Path, help="output directory (default: results/<name>)")
    parser.add_argument("--workers", type=int, help="parallel worker processes")
    parser.add_argument("--num-scenarios", type=int, help="override the number of scenarios")
    parser.add_argument("--budgets", type=float, nargs="+", help="override the budgets (s)")


def run(args: argparse.Namespace) -> int:
    """Run the label pipeline from parsed arguments."""
    config = load_label_config(args.config)
    if args.workers:
        config = replace(config, workers=args.workers)
    if args.num_scenarios:
        config = replace(config, scenarios=replace(config.scenarios, count=args.num_scenarios))
    if args.budgets:
        config = replace(config, budgets_seconds=tuple(args.budgets))
    run_labels(config, args.output or Path("results") / f"labels-{args.config.stem}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run as a stand-alone program."""
    parser = argparse.ArgumentParser(description="Generate rollout labels.")
    add_arguments(parser)
    return run(parser.parse_args(argv))
