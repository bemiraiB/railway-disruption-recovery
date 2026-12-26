# Group size with 200 to 400 trains, 22 December 2026

**Verdict: fail.** Choosing the group size per scenario gains nothing over always using size 8.

| Trains | Smallest gain at 15 s and 30 s | Lower end of its 95 % interval | Pass (at least +1.5 %, interval above 0) |
|---|---|---|---|
| 200 | +0.2 % | -1.1 % | no |
| 300 | -0.6 % | -2.7 % | no |
| 400 | -0.6 % | -1.7 % | no |

## Setup

*   540 runs: 15 scenarios each with 200, 300 and 400 trains, group sizes 8, 16 and 32, four solver seeds, 60 s, one
    core per run. Delay is read at 5, 15, 30 and 60 s.
*   The timetables were improved before the breakdown (`configs/scenarios/large_*_polished.yaml`).
*   The gain is honest: the size is chosen on some solver seeds and scored on the others.
*   The rule is stated at the top of `scripts/analyse_large_headroom.py`: at least one train count has to pass.

Size 8 was best on average for every train count and at every time. Full tables: [analysis](analysis.md).

## Files

`runs.csv` (every run), `prepare.csv` (the scenarios), `analysis_*.csv`. Scripts: `scripts/large_headroom_run.py`,
`scripts/analyse_large_headroom.py`, pilot `scripts/large_pilot.py`.
