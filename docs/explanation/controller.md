# The controller

## The problem

MAPF-LNS improves a plan by repeatedly picking a **group** of trains and replanning them while
the others stay fixed. Small groups are fast but get stuck; large groups find bigger
improvements but each attempt is slow. Which size is best depends on **how much time is left**,
and the sweep shows the best setting changes with the budget (size 8 at 1 s, 16 from 5 s).

## What the controller does

The budget is split into 8 **epochs**. At the start of each one the controller sees 12 numbers
(the [features](../reference/python-core.md#rail_recovery.core.features)): the share of the
budget left, the delay compared with the start, how much the last epoch helped, how often its
attempts were accepted, the last group size, and so on. It predicts, for every action, how much
delay would be left at the end, and picks the lowest.

## How it learns

1. **Teacher.** From a paused search, the teacher tries every action for one epoch and lets
   the best fixed setting finish. The action that ends with the least delay is the teacher's
   choice ([ADR-0005](../adr/0005-rollout-labels.md)).
2. **Imitation.** A small model learns to predict the teacher's costs from the 12 features
   ([ADR-0006](../adr/0006-model-and-inference.md)).
3. **DAgger.** The first model's own mistakes lead to states the teacher never visited; those
   states are labelled too and the model is retrained.

## Staying safe

If the budget is outside the trained range, a feature is far outside what training saw, or the
model file does not match the code, the controller uses the best fixed action instead and
records why. A fallback can never be worse than the reference method.

## How we know it works

[ADR-0007](../adr/0007-evaluation-protocol.md): held-out test scenarios, paired per-scenario
comparisons with the best fixed setting, a bootstrap lower bound for the main result, and
strong rivals (open-loop schedule, bandit, hindsight oracle, the teacher itself).
