# Why the version of 23 December is better on Wabtec, 26 December 2026

**Answer: its starting plan.** The version of 23 December starts the train-order search from price-based plans, SPRINT-Rail from
route repair. On the Wabtec cases route repair gets stuck. The [plan](pass-rule.md) was written before the runs; parts of the same program were
swapped by its options, and SPRINT-Rail was not changed.

| Part swapped, 32 Wabtec cases | 60 s | 10 s |
|---|---|---|
| Start: prices instead of route repair | **-11.4 % (-14.0 to -8.7)** | **-10.8 % (-13.8 to -7.8)** |
| Race between the 4 best priced plans | -1.9 % (-3.4 to -0.5) | -0.9 % (-2.8 to 1.1) |
| 70 % of the time for the train-order search | +2.1 % (-0.9 to 5.6) | +1.4 % (-1.3 to 4.0) |
| Whole version of 23 December against SPRINT-Rail | -11.3 % (-13.1 to -9.5) | -10.4 % (-12.2 to -8.6) |

Change in score with 95 % interval over cases; minus is better. With three runs of 60 s per case, the typical run of the version of 23 December
is below the best known score on 15 of the 32 cases, SPRINT-Rail's on 3.

At the handover SPRINT-Rail's score is 1.5 to 2.6 times the best known one on Wabtec, and at most 1.13 times on the
Norwegian cases. **Why route repair gets stuck is not proven.** Many Wabtec trains stand on a track at the start, which may matter.

## Elsewhere the version of 23 December is worse

| Problems, 10 s | Version of 23 December against SPRINT-Rail |
|---|---|
| 9 Indian lines | +0.8 % (-0.5 to 3.2), a tie |
| 6 Indian networks | +11.1 % (2.9 to 19.8) |
| Norwegian cases with new delays | +1.8 % (0.5 to 3.2) |
| More spare time | +1.5 % (0.1 to 3.6) |
| Simulator, 200 trains | +34.5 % (24.0 to 48.0) |
| Simulator, 400 trains | +395 % (286 to 541) |

These problems had been used before, so this is a comparison, not a new test. It speaks for keeping SPRINT-Rail as the
method for recovery; the choice between the two versions is the team's and is still open.

## Files

`runs-wabtec.jsonl` (384 runs), `runs-indian-public.jsonl` (276), `runs-simulator.csv` (174) and `summary.txt`. All plans are valid. Scripts:
`research/2026-12-26-wabtec-diagnosis/`.
