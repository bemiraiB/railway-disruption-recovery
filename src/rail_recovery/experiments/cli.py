"""One command for every experiment stage: ``rail-recovery <stage>``.

Purpose:
    A single, discoverable entry point for the pipeline, in the order the
    stages run: ``sweep`` -> ``gates`` -> ``labels`` -> ``train`` ->
    ``fit-schedule`` -> ``evaluate``. Each stage keeps its own module and
    options; this file only dispatches.

Inputs:
    A stage name followed by that stage's options (``--help`` lists them).

Outputs:
    The stage's exit code.

Example:
    rail-recovery labels --config configs/labels/train.yaml --output results/labels
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence

from rail_recovery.experiments.evaluation import cli as evaluate_cli
from rail_recovery.experiments.gates import runner as gates_cli
from rail_recovery.experiments.labels import cli as labels_cli
from rail_recovery.experiments.schedule import runner as schedule_cli
from rail_recovery.experiments.sweep import cli as sweep_cli
from rail_recovery.experiments.training import cli as train_cli

STAGES = {
    "gates": (gates_cli, "Gates 0-1: noise floor and replanning-order check"),
    "labels": (labels_cli, "generate rollout labels (or a DAgger round)"),
    "train": (train_cli, "train the learned controller from labels"),
    "fit-schedule": (schedule_cli, "fit the open-loop schedule baseline"),
    "evaluate": (evaluate_cli, "evaluate all methods on held-out scenarios"),
}


def main(argv: Sequence[str] | None = None) -> int:
    """Parse the stage and run it."""
    args = list(sys.argv[1:] if argv is None else argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    if args and args[0] == "sweep":
        return sweep_cli.main(args[1:])
    parser = argparse.ArgumentParser(prog="rail-recovery", description=__doc__.splitlines()[0])
    stages = parser.add_subparsers(dest="stage", required=True, metavar="stage")
    stages.add_parser("sweep", help="sweep fixed group sizes and budgets")
    for name, (module, help_text) in STAGES.items():
        module.add_arguments(stages.add_parser(name, help=help_text))
    parsed = parser.parse_args(args)
    return int(STAGES[parsed.stage][0].run(parsed))


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
