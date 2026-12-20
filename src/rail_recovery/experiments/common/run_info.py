"""Provenance records written next to every experiment's results.

Purpose:
    Record what produced a results folder: the resolved config, the git
    commit, package and simulator versions, the machine and CPU, and hashes of
    input files such as label sets or models, so every number can be traced.

Inputs:
    The output folder, a JSON-serialisable config dictionary, the elapsed
    time and optional extra fields and files to hash; optionally a stage
    name and metrics to log to MLflow.

Outputs:
    ``run_info.json`` in the output folder; helper functions return the git
    commit and file hashes.

Example:
    >>> write_run_info(Path("results/smoke"), {"budget": 1.0}, elapsed=3.2)
    PosixPath('results/smoke/run_info.json')
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
from collections.abc import Mapping
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any


def git_commit() -> str:
    """Current commit hash with a ``-dirty`` suffix for local changes, or ``"unknown"``.

    Outside a git checkout (such as a source archive on a cloud VM) the
    ``RAIL_RECOVERY_GIT_COMMIT`` environment variable supplies it.
    """
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return os.environ.get("RAIL_RECOVERY_GIT_COMMIT", "unknown")
    return f"{commit}-dirty" if dirty else commit


def sha256_file(path: str | Path) -> str:
    """SHA-256 hex digest of a file's bytes."""
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def cpu_name() -> str:
    """Human-readable CPU model, or the platform's processor string."""
    if platform.system() == "Windows":
        try:
            output = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"],
                check=True,
                capture_output=True,
                text=True,
                timeout=20,
            ).stdout.strip()
            if output:
                return output
        except (OSError, subprocess.SubprocessError):
            pass
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or "unknown"


def _package_version(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "unknown"


def write_run_info(
    output_dir: Path,
    config: Mapping[str, Any],
    elapsed: float,
    *,
    extra: Mapping[str, Any] | None = None,
    hashed_files: Mapping[str, str | Path] | None = None,
    stage: str | None = None,
    metrics: Mapping[str, float] | None = None,
) -> Path:
    """Write ``run_info.json`` to ``output_dir`` and return its path.

    With ``stage`` set, the run is also logged to MLflow (if available) with
    ``metrics`` and the folder's small output files.
    """
    import rail_recovery._lns_core as _lns_core
    from rail_recovery import __version__

    info: dict[str, Any] = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "elapsed_seconds": round(elapsed, 2),
        "git_commit": git_commit(),
        "config": dict(config),
        "versions": {
            "rail_recovery": __version__,
            "lns_core": _lns_core.version(),
            "flatland_rl": _package_version("flatland-rl"),
            "scikit_learn": _package_version("scikit-learn"),
            "python": platform.python_version(),
        },
        "machine": {
            "platform": platform.platform(),
            "cpu": cpu_name(),
            "cpu_count": os.cpu_count(),
        },
    }
    if hashed_files:
        info["input_sha256"] = {key: sha256_file(path) for key, path in hashed_files.items()}
    if extra:
        info.update(extra)
    path = Path(output_dir) / "run_info.json"
    path.write_text(json.dumps(info, indent=2), encoding="utf-8")
    if stage is not None:
        from rail_recovery.experiments.common.tracking import log_run

        tags = {"git_commit": info["git_commit"], "cpu": str(info["machine"]["cpu"])}
        log_run(stage, info["config"], metrics or {}, Path(output_dir), tags)
    return path
