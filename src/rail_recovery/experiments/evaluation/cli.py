"""Command line for the evaluation: ``rail-recovery evaluate``.

Purpose:
    Load an evaluation config, apply overrides and run the evaluation.

Inputs:
    ``--config`` (a ``configs/evaluation/*.yaml`` file), ``--output`` and
    optional ``--workers`` and ``--num-scenarios``.

Outputs:
    The evaluation's files in the output directory; prints the report.

Example:
    rail-recovery evaluate --config configs/evaluation/test.yaml --output results/evaluation
"""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from rail_recovery.experiments.evaluation.config import load_evaluation_config
from rail_recovery.experiments.evaluation.runner import run_evaluation


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """Options of the evaluate command."""
    parser.add_argument("--config", type=Path, required=True, help="evaluation config YAML")
    parser.add_argument("--output", type=Path, help="output directory (default: results/<name>)")
    parser.add_argument("--workers", type=int, help="parallel worker processes")
    parser.add_argument("--num-scenarios", type=int, help="override the number of scenarios")


def run(args: argparse.Namespace) -> int:
    """Evaluate from parsed arguments."""
    config = load_evaluation_config(args.config)
    if args.workers:
        config = replace(config, workers=args.workers)
    if args.num_scenarios:
        config = replace(config, scenarios=replace(config.scenarios, count=args.num_scenarios))
    output = args.output or Path("results") / f"evaluation-{args.config.stem}"
    run_evaluation(config, output)
    print((output / "report.md").read_text(encoding="utf-8"))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run as a stand-alone program."""
    parser = argparse.ArgumentParser(description="Evaluate controllers on held-out scenarios.")
    add_arguments(parser)
    return run(parser.parse_args(argv))
