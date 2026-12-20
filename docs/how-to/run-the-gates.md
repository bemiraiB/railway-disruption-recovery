# Run the gates

The gates are cheap checks on development scenarios before the expensive stages.

**Gates 0 and 1** measure the noise floor (how much one scenario varies across solver seeds)
and whether the replanning order matters:

```bash
rail-recovery gates --config configs/gates/dev.yaml --output results/gates
```

Read `gates.md` in the output folder. If it says the order **joins** the action space, add the
orders to `policy.replan_orders` in `configs/sweeps/train.yaml` before the training sweep.

**Gate 2** asks whether the rollout teacher beats the best fixed setting and the open-loop
schedule. It is an ordinary evaluation with its own config, run after the training sweep and the
schedule fit:

```bash
rail-recovery evaluate --config configs/gates/headroom.yaml --output results/gate2
```

If the teacher does not beat the schedule by more than the noise floor at any budget, stop: a
learned controller cannot be expected to do better than its teacher.
