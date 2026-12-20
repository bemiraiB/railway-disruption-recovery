"""Execute a plan in Flatland 3 and capture the state when it is disrupted.

Time convention: "time t" is the environment after ``t`` calls to ``step``
(``env._elapsed_steps == t``). A plan gives each train's state at every time.

Flatland rules this module relies on (verified by the tests):

- A train enters the map at its initial cell one step after it becomes ready
  to depart, which is one step after its earliest departure time.
- A train is removed from the map in the same step it reaches its target.
- A train given ``STOP_MOVING`` stays where it is.
- A malfunction stops a train for ``k`` steps. If the malfunction counter reads
  ``c`` at time ``t``, the train can move again at time ``t + c + 1``.

Purpose:
    Run a plan step by step in Flatland, detect when a train leaves its plan, and
    snapshot every train's state for replanning.

Inputs:
    A ``RailEnv`` and one :class:`TrainPath` (or ``None``) per train.

Outputs:
    Per-step :class:`StepReport` objects and :class:`TrainSnapshot` tuples; raises
    :class:`PlanExecutionError` on unexplained deviations.

Example:
    >>> executor = PlanExecutor(env)
    >>> report = executor.step(paths)
    >>> trains = executor.snapshot(paths)
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from flatland.envs.rail_env import RailEnv
from flatland.envs.rail_env_action import RailEnvActions
from flatland.envs.step_utils.states import TrainState
from numpy.typing import NDArray

from rail_recovery.adapters.flatland.rail_env import (
    cell_index,
    movement_action,
    position_state,
    transition_masks,
)
from rail_recovery.core.domain import TrainPath, TrainSnapshot, TrainStatus


class PlanExecutionError(RuntimeError):
    """Raised when Flatland does not follow a plan and no malfunction explains it."""


@dataclass(frozen=True)
class StepReport:
    """What happened in one environment step."""

    time: int
    new_malfunctions: tuple[int, ...]
    deviations: tuple[int, ...]

    @property
    def is_disrupted(self) -> bool:
        """True when the plan must be repaired."""
        return bool(self.new_malfunctions or self.deviations)


class PlanExecutor:
    """Steps a Flatland environment along a plan, one time step at a time."""

    def __init__(self, env: RailEnv, masks: NDArray[Any] | None = None) -> None:
        """Wrap ``env``; ``masks`` defaults to :func:`transition_masks` of ``env``."""
        self.env = env
        self.width = env.width
        self.masks = transition_masks(env) if masks is None else masks

    @property
    def time(self) -> int:
        """Current time step of the environment."""
        return int(self.env._elapsed_steps)

    @property
    def episode_done(self) -> bool:
        """True when Flatland accepts no more steps."""
        return bool(self.env.dones["__all__"])

    def actions_for_next_step(self, paths: Sequence[TrainPath | None]) -> dict[int, RailEnvActions]:
        """Actions that move every train to its planned state at ``time + 1``."""
        next_time = self.time + 1
        actions: dict[int, RailEnvActions] = {}
        for agent in self.env.agents:
            path = paths[agent.handle]
            if agent.state == TrainState.DONE or path is None:
                continue
            if agent.position is None:
                if path.start_time == next_time:
                    actions[agent.handle] = RailEnvActions.MOVE_FORWARD
                continue
            current = position_state(agent.position, agent.direction, self.width)
            following = path.state_at(next_time)
            if following is None or following == current:
                actions[agent.handle] = RailEnvActions.STOP_MOVING
            else:
                actions[agent.handle] = movement_action(current, following, self.masks, self.width)
        return actions

    def step(self, paths: Sequence[TrainPath | None]) -> StepReport:
        """Advance one step along ``paths`` and report malfunctions and deviations."""
        if self.episode_done:
            raise PlanExecutionError("The Flatland episode has already ended")
        malfunctions_before = [
            agent.malfunction_handler.num_malfunctions for agent in self.env.agents
        ]
        self.env.step(self.actions_for_next_step(paths))
        time = self.time

        new_malfunctions = []
        deviations = []
        for agent in self.env.agents:
            handle = agent.handle
            if agent.state != TrainState.DONE and (
                agent.malfunction_handler.num_malfunctions > malfunctions_before[handle]
            ):
                new_malfunctions.append(handle)
            if not self._matches_plan(agent, paths[handle], time):
                deviations.append(handle)
        return StepReport(time, tuple(new_malfunctions), tuple(deviations))

    def _matches_plan(self, agent: Any, path: TrainPath | None, time: int) -> bool:
        is_done = bool(agent.state == TrainState.DONE)
        if path is None or time >= path.arrival_time:
            return is_done
        if time < path.start_time:
            return agent.position is None and not is_done
        if agent.position is None:
            return False
        return position_state(agent.position, agent.direction, self.width) == path.state_at(time)

    def snapshot(self, paths: Sequence[TrainPath | None] | None) -> tuple[TrainSnapshot, ...]:
        """Describe every train for the planner at the current time.

        ``paths`` is the plan the trains were following (``None`` before the
        first plan). Pending movement commands are cancelled, as a dispatcher
        would do when issuing a new plan, so trains only move when told to.
        """
        time = self.time
        trains = []
        for agent in self.env.agents:
            agent.action_saver.clear_saved_action()
            reference = None if paths is None else paths[agent.handle]
            target = cell_index(agent.target, self.width)
            counter = agent.malfunction_handler.malfunction_down_counter

            if agent.state == TrainState.DONE:
                trains.append(TrainSnapshot(agent.handle, TrainStatus.DONE, target))
                continue

            if agent.position is None:
                trains.append(
                    TrainSnapshot(
                        handle=agent.handle,
                        status=TrainStatus.OFF_MAP,
                        target_cell=target,
                        earliest_move_time=self._earliest_entry(agent, time, counter),
                        entry_state=position_state(
                            agent.initial_position, agent.initial_direction, self.width
                        ),
                        reference_path=reference,
                        reference_time=-1,
                    )
                )
                continue

            current = position_state(agent.position, agent.direction, self.width)
            reference_time = -1
            if reference is not None:
                if reference.state_at(time) == current:
                    reference_time = time
                elif reference.state_at(time - 1) == current:
                    reference_time = time - 1
                else:
                    raise PlanExecutionError(
                        f"Train {agent.handle} is more than one step away from its plan"
                    )
            trains.append(
                TrainSnapshot(
                    handle=agent.handle,
                    status=TrainStatus.ON_MAP,
                    target_cell=target,
                    earliest_move_time=time + counter + 1,
                    current_state=current,
                    reference_path=reference,
                    reference_time=reference_time,
                )
            )
        return tuple(trains)

    @staticmethod
    def _earliest_entry(agent: Any, time: int, counter: int) -> int:
        """First time step at which an off-map train can be on its initial cell."""
        departure = int(agent.earliest_departure)
        if agent.state == TrainState.READY_TO_DEPART:
            return time + 1
        if agent.state == TrainState.MALFUNCTION_OFF_MAP:
            release = time + counter + 1
            return release if release >= departure else departure + 1
        # WAITING: becomes ready at the first step >= its earliest departure.
        return max(time + 1, departure) + 1
