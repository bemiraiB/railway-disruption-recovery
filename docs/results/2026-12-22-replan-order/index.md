# Replanning order and group size, 22 December 2026

**Verdict: fail.** Choosing the replanning order and the group size per scenario does not beat one fixed setting. After this third
failed check the learned controller was stopped, and the work turned to better repair methods.

| Trains | Smallest gain at 15 s and 30 s | Lower end of the 95 % interval | Pass (at least +1.5 %, interval above 0) |
|---|---|---|---|
| 200 | -2.2 % | -3.5 % | no |
| 400 | -1.3 % | -4.1 % | no |

## Setup

*   960 runs: 10 scenarios each with 200 and 400 trains, four orders (random, most delayed first, shortest and longest
    route first), group sizes 4, 8 and 16, four solver seeds, 30 s, one core per run.
*   The setting is chosen on some solver seeds and scored on the others, as in the
    [group-size check](../2026-12-22-headroom-large/index.md).
*   The rule is stated at the top of `scripts/analyse_order_headroom.py`.

Full tables: [analysis](analysis.md). Data: `runs.csv`, `prepare.csv`, `analysis_*.csv`.
