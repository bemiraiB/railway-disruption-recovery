"""Budget-conditioned search control for railway disruption recovery.

The package follows a ports-and-adapters layout (see ``docs/adr/0002``):

- :mod:`rail_recovery.core`: pure logic (domain types, actions, features,
  controllers, episode loop, model inference). Imports only NumPy.
- :mod:`rail_recovery.adapters`: the C++ MAPF-LNS core and the Flatland 3
  simulator behind the interfaces ``core`` defines.
- :mod:`rail_recovery.experiments`: sweeps, gates, label generation, training,
  evaluation and reporting, with their command lines.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("railway-disruption-recovery")
except PackageNotFoundError:  # pragma: no cover - running from a source tree without install
    __version__ = "0.0.0"

__all__ = ["__version__"]
