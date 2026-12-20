"""Paths shared by the tests.

Purpose:
    Give tests in any subfolder the repository root and the configs folder
    without relative imports of ``conftest``.

Inputs:
    None.

Outputs:
    ``REPO_ROOT`` and ``CONFIGS`` as :class:`pathlib.Path` objects.

Example:
    >>> (CONFIGS / "scenarios" / "smoke.yaml").exists()
    True
"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIGS = REPO_ROOT / "configs"
