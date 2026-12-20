# Your first repair

In this tutorial you build the project, create a railway with a breakdown, repair it with a
fixed setting and then with a controller, and compare the two. You need Python 3.10 or 3.11 and
a C++ compiler (Visual Studio Build Tools on Windows, `build-essential` on Linux).

## 1. Install

```bash
python -m venv .venv
.venv/Scripts/activate        # Linux and macOS: source .venv/bin/activate
pip install --no-deps -r requirements.txt
```

The last line also compiles the C++ planner. Check it worked:

```bash
python -c "import rail_recovery._lns_core as core; print(core.version())"
```

## 2. Make a scenario with a breakdown

```python
from rail_recovery.adapters.flatland.scenarios import (
    generate_disruption_scenario,
    load_scenario_config,
)

config = load_scenario_config("configs/scenarios/smoke.yaml")
scenario = generate_disruption_scenario(config, seed=2)
print(scenario.num_active_trains, "trains still running at step", scenario.time_step)
```

## 3. Repair it with one fixed setting

Every method runs through the same **episode loop**, which owns the clock: the budget starts
before the safe first plan is built, and only plans found within the budget count.

```python
from rail_recovery.adapters.lns.session import CppLnsSession
from rail_recovery.core.actions import Action
from rail_recovery.core.episode import EpisodeConfig, run_episode
from rail_recovery.core.policies import FixedController

make = lambda: CppLnsSession.create(scenario.problem, seed=0)
fixed = run_episode(make, FixedController(Action(4)), EpisodeConfig(budget_seconds=0.5))
print("delay", fixed.initial_delay, "->", fixed.final_delay)
```

## 4. Let a controller choose

The bandit controller needs no training: it tries actions and keeps the ones that pay off.

```python
from rail_recovery.core.actions import ActionSpace
from rail_recovery.core.policies import ThompsonBanditController

space = ActionSpace.grid([2, 4, 8], ["random"])
bandit = run_episode(make, ThompsonBanditController(space), EpisodeConfig(budget_seconds=0.5))
print("delay", bandit.initial_delay, "->", bandit.final_delay)
print([d.action for d in bandit.decisions])
```

## 5. What you learned

* A scenario is a Flatland railway frozen at the moment of a breakdown.
* A **session** holds the current plan and improves it one segment at a time.
* A **controller** picks the action (group size and order) for each segment.
* The **episode loop** times everything the same way, so methods can be compared fairly.

Next, run the whole pipeline on a small example: see
[configs/pipeline/smoke](https://github.com/bemiraiB/railway-disruption-recovery/tree/main/configs/pipeline/smoke)
and the how-to guides.
