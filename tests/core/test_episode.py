"""Tests of the episode loop, features and observation tracking on the fake session.

Purpose:
    Check epoch boundaries, scoring at the budget, curve timing, skipped
    epochs, controller feedback and the feature vector's guards.

Inputs:
    :class:`tests.fakes.FakeSession` on a virtual clock.

Outputs:
    Test pass or fail.

Example:
    pytest tests/core/test_episode.py
"""

from __future__ import annotations

import math

import numpy as np
import pytest
from tests.fakes import FakeSession, VirtualClock

from rail_recovery.core.actions import Action
from rail_recovery.core.episode import EpisodeConfig, run_episode
from rail_recovery.core.features import FEATURE_NAMES, extract_features
from rail_recovery.core.observation import Observation, ObservationTracker
from rail_recovery.core.policies import Decision, EpisodeContext, FixedController
from rail_recovery.core.session import SegmentOutcome, SessionStatus


def _episode(controller, budget=0.05, epochs=8, setup=0.0):
    clock = VirtualClock()
    result = run_episode(
        lambda: FakeSession(clock=clock, setup_seconds=setup),
        controller,
        EpisodeConfig(budget_seconds=budget, epochs=epochs),
        clock=clock,
    )
    return result, clock


class Recorder:
    """Controller that records what it is shown."""

    name = "recorder"

    def __init__(self, epochs=None, action=None):
        self.epochs = epochs
        self.action = action or Action(8)
        self.seen: list[Observation] = []
        self.feedback: list[Observation] = []

    def reset(self, context: EpisodeContext) -> None:
        self.context = context

    def act(self, observation: Observation) -> Decision:
        self.seen.append(observation)
        return Decision(self.action)

    def observe(self, observation: Observation) -> None:
        self.feedback.append(observation)


def test_episode_scores_at_budget_and_respects_epochs():
    recorder = Recorder()
    result, clock = _episode(recorder, budget=0.04)
    assert [o.epoch for o in recorder.seen] == list(range(8))
    assert len(recorder.feedback) == 8
    assert recorder.context.epochs == 8
    assert result.initial_delay == 1000
    assert result.final_delay < 1000
    assert all(p.elapsed_seconds <= clock.now + 1e-12 for p in result.curve)
    times = [p.elapsed_seconds for p in result.curve]
    assert times == sorted(times)
    # an iteration may overrun the deadline, but the score never uses it
    in_budget = [p for p in result.curve if p.elapsed_seconds <= 0.04]
    assert result.final_delay == in_budget[-1].total_delay


def test_controller_epochs_override_config():
    recorder = Recorder(epochs=2)
    result, _ = _episode(recorder)
    assert len(result.decisions) == 2


def test_setup_time_counts_against_budget():
    recorder = Recorder()
    result, _ = _episode(recorder, budget=0.04, setup=0.03)
    assert recorder.seen[0].fraction_left == pytest.approx(0.25)
    skipped = [d for d in result.decisions if not d.ran]
    assert len(skipped) == 6  # epochs ending before 0.03 s have no time left
    assert result.curve[0].elapsed_seconds == pytest.approx(0.03)


def test_setup_longer_than_budget_gives_nan():
    result, _ = _episode(Recorder(), budget=0.01, setup=0.02)
    assert math.isnan(result.final_delay)
    assert not any(d.ran for d in result.decisions)


def test_fixed_controller_runs_one_segment():
    result, _ = _episode(FixedController(Action(16)))
    assert [d.action for d in result.decisions] == ["g16-random"]
    assert result.controller == "fixed-g16-random"


def test_tracker_counts_epochs_without_improvement():
    tracker = ObservationTracker(1.0, 8)
    flat = SegmentOutcome(5, 0, 0, 100, 100, 0.1)
    tracker.record(Action(4), flat)
    tracker.record(Action(4), flat)
    status = SessionStatus(100, 200, (100,), 1, 0.2, 10)
    assert tracker.observe(2, 0.8, status).epochs_since_improvement == 2
    tracker.record(Action(4), SegmentOutcome(5, 1, 0, 100, 90, 0.1))
    assert tracker.observe(3, 0.7, status).epochs_since_improvement == 0


def test_features_first_epoch_and_guards():
    status = SessionStatus(0, 0, (0, 0), 0, 0.0, 0)
    observation = Observation(1.0, 1.0, 0, 8, status)
    values = dict(zip(FEATURE_NAMES, extract_features(observation, 8), strict=True))
    assert len(values) == 12
    assert values["budget_fraction_left"] == 1.0
    assert values["delay_ratio"] == 0.0  # zero denominators give 0
    assert values["log2_last_group_size"] == 3.0
    assert values["last_drop"] == values["last_accept_rate"] == 0.0


def test_features_after_a_segment():
    status = SessionStatus(60, 100, (40, 20, 0), 3, 0.5, 20)
    outcome = SegmentOutcome(20, 5, 2, 80, 60, 0.5)
    observation = Observation(2.0, 1.0, 4, 8, status, Action(16), outcome, 1)
    values = dict(zip(FEATURE_NAMES, extract_features(observation, 8), strict=True))
    assert values["budget_fraction_left"] == 0.5
    assert values["delay_ratio"] == pytest.approx(0.6)
    assert values["delayed_share"] == pytest.approx(2 / 3)
    assert values["max_delay_share"] == pytest.approx(40 / 60)
    assert values["last_drop"] == pytest.approx(0.25)
    assert values["last_accept_rate"] == pytest.approx(0.25)
    assert values["last_fail_rate"] == pytest.approx(0.1)
    assert values["log10_last_iterations"] == pytest.approx(np.log10(21))
    assert values["log2_last_group_size"] == 4.0
    assert values["epochs_since_improvement"] == 1.0


def test_episode_config_validation():
    with pytest.raises(ValueError):
        EpisodeConfig(budget_seconds=0)
    with pytest.raises(ValueError):
        EpisodeConfig(budget_seconds=1, epochs=0)
