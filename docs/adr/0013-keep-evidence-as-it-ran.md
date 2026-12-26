# ADR-0013: Keep the evidence of a test exactly as it ran

*   **Status:** Proposed
*   **Date:** 2026-12-26

## Context and problem statement

Between 20 and 26 December each test had its pass rule written first, and most froze their code with SHA-256 hashes.
The scripts and the DISPLIB solver do not meet the style rules of [ADR-0008](0008-engineering-guardrails.md).
Cleaning them up would break the hashes, and nobody could check any more that the published code is the tested code.

## Options

1.  Bring everything to the house style.
2.  Leave the evidence out of the repository.
3.  Keep it unchanged in marked folders that are exempt from the style rules.

## Decision

Option 3.

| Folder | Holds | Rule |
|---|---|---|
| `docs/results/<date>-<test>/` | pass rule, hashes, every run, verdict | rules and runs are never edited; `index.md` may get corrections |
| `research/<date>-<topic>/` | scripts that were used once | kept as they ran, paths included |
| `solvers/displib/` | the frozen solver | changes need a new test |

A failed test gets the same folder as a passed one.

## Consequences

*   `sha256sum` on a listed file shows whether it is the tested one. Two known differences are stated in the
    [SPRINT-Rail result](../results/2026-12-25-sprint-rail/index.md).
*   Scripts in `research/` contain paths of the machines they ran on and may need changes to run elsewhere.
*   `ruff`, the length check and the header check skip these folders. The solver has its own CI job.
*   Data that may not be republished stays out ([data and licences](../explanation/data-and-licences.md)).
