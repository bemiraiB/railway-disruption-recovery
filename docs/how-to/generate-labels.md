# Generate labels

Labels teach the controller. For each visited state the **rollout teacher** clones the search,
tries every action for one epoch, lets the best fixed action finish the run, and records the
delay left at the deadline. All actions share the same random seeds, so their differences are
not swamped by noise.

```bash
rail-recovery labels --config configs/labels/train.yaml --output results/labels --workers 6
```

The config needs `actions_file` from the training sweep. Key settings:

| Key | Meaning |
|---|---|
| `continuation_seeds` | rollouts per action and state (more is less noisy and slower) |
| `follow_teacher_probability` | how often the walk follows the teacher (else a random action) |
| `epochs` | decision points per run |

**DAgger round.** After training a first model, label the states *that model* visits:

```bash
rail-recovery labels --config configs/labels/dagger.yaml --output results/labels-dagger
```

Output: `labels.csv` (one row per state; columns in [Output files](../reference/outputs.md)).
