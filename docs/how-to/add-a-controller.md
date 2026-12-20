# Add a controller

A controller is any class with a `name`, an `epochs` attribute and three methods:

```python
from rail_recovery.core.actions import Action
from rail_recovery.core.observation import Observation
from rail_recovery.core.policies import Decision, EpisodeContext


class GrowingController:
    """Start with small groups and double the size every two epochs."""

    name = "growing"
    epochs = 8          # or None to use the episode default

    def reset(self, context: EpisodeContext) -> None:
        self.budget = context.budget_seconds

    def act(self, observation: Observation) -> Decision:
        size = min(32, 2 ** (1 + observation.epoch // 2))
        return Decision(Action(size))

    def observe(self, observation: Observation) -> None:
        pass            # feedback after each segment, if you need it
```

1. Put it in `src/rail_recovery/core/policies/` (core code must not import Flatland, the C++
   module or experiments; `tests/test_architecture.py` enforces this).
2. Test it with the fake session in `tests/fakes.py`, which runs in milliseconds.
3. Register a method name in `experiments/evaluation/methods.py` and `config.py`, then list it
   under `methods:` in an evaluation config.
