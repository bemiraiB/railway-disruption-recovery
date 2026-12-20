"""Tests of rollout labelling, the state walk and model training on the fake session.

Purpose:
    Check that rollouts leave the session untouched, that the teacher's tie
    rule favours the base action, that walks produce well-formed label rows,
    and that training selects, exports and reproduces a model.

Inputs:
    :class:`tests.fakes.FakeSession` episodes and the label rows they give.

Outputs:
    Test pass or fail.

Example:
    pytest tests/experiments/test_labels_training.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from tests.fakes import FakeSession, VirtualClock

from rail_recovery.core.actions import Action, ActionSpace
from rail_recovery.core.features import FEATURE_NAMES
from rail_recovery.core.model.artifact import load_model, save_model
from rail_recovery.core.session import SegmentRequest
from rail_recovery.experiments.common.parallel import choose_cpus, run_jobs
from rail_recovery.experiments.labels.rollout import RolloutCosts, rollout_costs
from rail_recovery.experiments.labels.walk import walk_episode
from rail_recovery.experiments.training.dataset import load_dataset, regret_targets
from rail_recovery.experiments.training.fit import (
    TrainingConfig,
    fit_controller,
    offline_policy_regret,
)

SPACE = ActionSpace.grid([2, 8, 32], ["random"])
BASE = Action(8)


def _walk(seed: int, initial: int, follow: float = 0.7):
    clock = VirtualClock()
    return walk_episode(
        lambda: FakeSession(initial_delay=initial, clock=clock),
        SPACE,
        BASE,
        budget_seconds=0.02,
        epochs=4,
        continuation_seeds=2,
        rng=np.random.default_rng(seed),
        follow_probability=follow,
        tag={"scenario_seed": seed},
        clock=clock,
    )


def test_rollouts_do_not_change_the_session():
    session = FakeSession()
    before = session.status()
    costs = rollout_costs(session, SPACE, BASE, 0.005, 0.02, seeds=(1, 2))
    assert session.status() == before
    assert costs.mean.shape == (3,)
    assert costs.teacher_action == Action(32)  # the fake rewards large groups


def test_teacher_prefers_base_within_one_standard_error():
    costs = RolloutCosts(SPACE.actions, np.array([10.0, 10.5, 12.0]), np.ones(3), BASE)
    assert costs.teacher_action == BASE
    assert costs.regret() == pytest.approx([0.0, 0.5 / 10.5, 2 / 10.5])


def test_walk_rows_have_the_label_columns():
    result = _walk(seed=7, initial=1000)
    assert 1 <= len(result.rows) <= 4
    row = result.rows[0]
    assert row["state_id"] == "7-0.02-0"
    assert all(f"f_{name}" in row for name in FEATURE_NAMES)
    assert {f"cost_{a.name}" for a in SPACE} <= row.keys()
    assert result.final_delay < result.initial_delay


def test_teacher_walk_is_not_worse_than_base():
    teacher = _walk(seed=1, initial=1000, follow=1.0)
    clock = VirtualClock()
    base = FakeSession(clock=clock)
    base.run(SegmentRequest(BASE, max_seconds=0.02))
    assert teacher.final_delay <= base.status().total_delay


def test_training_selects_exports_and_reproduces(tmp_path):
    rows = [row for seed in range(6) for row in _walk(seed, 600 + 100 * seed).rows]
    path = tmp_path / "labels.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    data = load_dataset([path])
    assert data.features.shape == (len(rows), len(FEATURE_NAMES))
    bundle, report = fit_controller(data, TrainingConfig(folds=3, mlp_max_iter=300))
    assert report["chosen"] in report["cv_offline_regret"]
    save_model(tmp_path / "model", bundle)
    loaded = load_model(tmp_path / "model")
    np.testing.assert_allclose(
        loaded.model.predict(data.features), bundle.model.predict(data.features)
    )
    again, _ = fit_controller(data, TrainingConfig(folds=3, mlp_max_iter=300))
    np.testing.assert_allclose(
        again.model.predict(data.features), bundle.model.predict(data.features)
    )


def test_regret_and_offline_policy_regret():
    costs = np.array([[10.0, 12.0, 20.0], [30.0, 15.0, 15.0]])
    regret = regret_targets(costs, np.array([1, 1]))
    assert regret[0] == pytest.approx([0.0, 2 / 12, 10 / 12])
    assert offline_policy_regret(np.array([[0, 1, 2], [2, 1, 0]]), regret) == 0.0


def test_parallel_helpers_in_process():
    assert list(run_jobs(pow, [(2, 3), (3, 2)], workers=1)) == [8, 9]
    assert choose_cpus(2, cpus=[4]) == [None, None]
    assert choose_cpus(2, cpus=[4, 6, 8]) == [4, 6]
