"""Command line for training: ``rail-recovery train``.

Purpose:
    Load one or more label files, select and fit the cost model, and write
    the model directory with a selection report.

Inputs:
    ``--labels`` (one or more ``labels.csv`` files) and ``--output`` (the
    model directory); optional ``--folds``.

Outputs:
    ``model.npz``, ``model_card.json`` and ``training_report.json``.

Example:
    rail-recovery train --labels results/labels/labels.csv --output models/controller-v1
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from collections.abc import Sequence
from pathlib import Path

from rail_recovery.core.model.artifact import save_model
from rail_recovery.experiments.common.run_info import write_run_info
from rail_recovery.experiments.training.dataset import load_dataset
from rail_recovery.experiments.training.fit import TrainingConfig, fit_controller

LOGGER = logging.getLogger(__name__)


def add_arguments(parser: argparse.ArgumentParser) -> None:
    """Options of the train command."""
    parser.add_argument("--labels", type=Path, nargs="+", required=True, help="labels.csv files")
    parser.add_argument("--output", type=Path, required=True, help="model directory")
    parser.add_argument("--folds", type=int, default=5, help="grouped CV folds")


def run(args: argparse.Namespace) -> int:
    """Train from parsed arguments."""
    started = time.perf_counter()
    data = load_dataset(args.labels)
    bundle, report = fit_controller(data, TrainingConfig(folds=args.folds))
    save_model(args.output, bundle)
    report["labels"] = [str(path) for path in args.labels]
    (args.output / "training_report.json").write_text(json.dumps(report, indent=2) + "\n")
    write_run_info(
        args.output,
        {"labels": report["labels"], "folds": args.folds, "chosen": report["chosen"]},
        time.perf_counter() - started,
        hashed_files={str(path): path for path in args.labels},
        stage="train",
        metrics={f"cv_regret.{k}": v for k, v in report["cv_offline_regret"].items()},
    )
    LOGGER.info("Chose %s (CV regret %.4f)", report["chosen"], bundle.card.cv_offline_regret)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run as a stand-alone program."""
    parser = argparse.ArgumentParser(description="Train the learned controller.")
    add_arguments(parser)
    return run(parser.parse_args(argv))
