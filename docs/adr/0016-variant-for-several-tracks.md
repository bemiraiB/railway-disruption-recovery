# ADR-0016: A separate variant for several tracks per step

*   **Status:** Proposed
*   **Date:** 2026-12-27. It records a choice made on 2026-12-26.

## Context and problem statement

30 of the 112 DISPLIB cases (`smi`, `swi`) hold several tracks in one step, with a release time per use, and `swi` also counts lateness on
the way. The [DISPLIB solver](../design/displib-solver.md) refuses them. Its files are frozen with a test.

## Options

1.  Extend the solver.
2.  Keep a variant apart, used only for these cases.
3.  Leave the 30 cases out.

## Decision

Option 2, in `research/2026-12-26-displib-benchmark/multi/`. Option 1 would change frozen code and slow the common case down. Option 3 would
hide a quarter of the benchmark.

## Consequences

*   All 112 cases can be reported, with the method and settings unchanged.
*   Route repair and order search now exist in one more copy. The variant has no priority, rivals or test suite; its plans were checked by DISPLIB's program.
*   If these cases become part of regular work, the variant should be merged into the solver, with a new test.
