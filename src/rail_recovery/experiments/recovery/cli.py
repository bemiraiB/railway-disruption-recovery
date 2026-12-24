"""Command line of the recovery test: prepare, run, analyse.

Purpose:
    Tie the timetables, the runner and the analysis together.

Inputs:
    A command and its options; see ``--help``.

Outputs:
    Timetables, ``runs.csv``, ``summary.csv``, ``comparisons.csv`` and a printed verdict.

Example:
    python scripts/run_recovery_check.py run --output results/recovery --cpus 0 1 2 3
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path

from rail_recovery.experiments.common.parallel import run_jobs
from rail_recovery.experiments.recovery.analysis import analyse
from rail_recovery.experiments.recovery.config import load_recovery_check
from rail_recovery.experiments.recovery.runner import run_all
from rail_recovery.experiments.recovery.timetables import DEFAULT_ROUNDS, prepare_timetable


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command; returns the process exit code."""
    parser = argparse.ArgumentParser(description="Compare safe-mix with its rivals on breakdowns")
    parser.add_argument("command", choices=["prepare", "run", "analyse"])
    parser.add_argument("--config", default="configs/recovery/check.yaml")
    parser.add_argument("--scenarios", help="scenario config (prepare)")
    parser.add_argument("--seeds", type=int, nargs=2, metavar=("FIRST", "LAST"))
    parser.add_argument("--rounds", type=int, default=DEFAULT_ROUNDS,
                        help="30-second timetable improvement rounds (prepare)")  # fmt: skip
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cpus", type=int, nargs="+", default=[0])
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    args.output.mkdir(parents=True, exist_ok=True)
    if args.command == "prepare":
        if args.scenarios is None or args.seeds is None:
            parser.error("prepare needs --scenarios and --seeds")
        jobs = [
            (args.scenarios, seed, str(args.output), args.rounds)
            for seed in range(args.seeds[0], args.seeds[1] + 1)
        ]
        for line in run_jobs(prepare_timetable, jobs, workers=len(args.cpus), cpus=args.cpus):
            print(line, flush=True)
    elif args.command == "run":
        run_all(load_recovery_check(args.config), args.output, args.cpus)
    else:
        for rule, passed in analyse(args.output / "runs.csv", args.output).items():
            print(f"{rule}: {'YES' if passed else 'NO'}")
    return 0
