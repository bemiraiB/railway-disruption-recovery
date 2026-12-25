"""Read what the recovery test runs: methods, breakdowns and solver seeds.

Purpose:
    Turn ``configs/recovery/*.yaml`` into typed settings, and reject options
    that do not exist.

Inputs:
    A YAML file with ``solver_seeds``, ``breakdowns`` and ``methods``.

Outputs:
    A :class:`RecoveryCheck`.

Example:
    >>> [method.name for method in load_recovery_check("configs/recovery/check.yaml").methods]
    ['safe_mix', 'lns', 'lns_30s', 'lns2', 'partial', 'arp', 'priced_mix']
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from rail_recovery.core.pricing import PricedRepairSettings
from rail_recovery.core.recovery import HandoverSettings, RecoveryMethod, RecoverySettings
from rail_recovery.experiments.recovery.breakdowns import Breakdown


@dataclass(frozen=True)
class Method:
    """One planner setting; its seed is replaced for every run."""

    name: str
    settings: RecoverySettings | PricedRepairSettings


@dataclass(frozen=True)
class RecoveryCheck:
    """Everything that is run on every timetable."""

    methods: tuple[Method, ...]
    breakdowns: tuple[Breakdown, ...]
    solver_seeds: tuple[int, ...]


def _method(name: str, raw: dict[str, Any]) -> Method:
    options = dict(raw)
    kind = options.pop("method")
    options["time_budget_seconds"] = float(options.pop("budget"))
    try:
        if kind == "arp":  # our earlier method: prices, clash repair, then LNS
            return Method(name, PricedRepairSettings(**options))
        if options.get("handover") is not None:  # {}: the standard settings
            options["handover"] = HandoverSettings(**options["handover"])
        return Method(name, RecoverySettings(method=RecoveryMethod(kind), **options))
    except TypeError as error:
        raise ValueError(f"{name}: {error}") from error


def load_recovery_check(path: str | Path) -> RecoveryCheck:
    """Read and validate one test plan."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return RecoveryCheck(
        methods=tuple(_method(name, options) for name, options in raw["methods"].items()),
        breakdowns=tuple(Breakdown(name, **o) for name, o in raw["breakdowns"].items()),
        solver_seeds=tuple(int(seed) for seed in raw["solver_seeds"]),
    )
