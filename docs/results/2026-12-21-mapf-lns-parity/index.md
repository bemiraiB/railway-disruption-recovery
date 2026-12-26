# MAPF-LNS parity check, 21 December 2026

**Result: our engine behaves like the original MAPF-LNS.** When both programs have done the
same number of LNS iterations, their solutions are equally good. Over all 32 instances, ours is
**+0.6 %** different, with a 95 % interval of **[-1.8 %, +3.1 %]**, inside the ±5 % equivalence
margin (Wilcoxon signed-rank p = 0.70). For a fixed time limit, ours ends **lower** on every map,
because it runs about 2.8 times as many iterations per second.

## Setup

- **Programs:** our C++ engine in MAPF-LNS mode (stay-at-target grid mode), and the authors'
  reference program (`third_party/mapf_lns`, commit `95785de`), built locally with MSVC on
  Windows. The only change to the reference program is that it reads its random seed from
  `LNS_SEED`.
- **Settings, the same for both:** prioritized planning (PP) for the first plan and for the
  repairs, adaptive LNS over the agent-based, map-based and random rules, neighbourhood size 8,
  60 s time limit (as in the paper).
- **Instances:** four maps from the paper, with the MovingAI "random" scenarios 1 to 8 and
  3 seeds each: 4 × 8 × 3 = 96 runs per program, 192 in all. The runs were shuffled and run on
  8 worker processes (Intel Core Ultra 155H), so both programs shared the machine's load equally.
- **Command:** `python scripts/run_parity.py --config configs/parity/paper_maps.yaml --out results/parity/paper_maps --workers 8`
  (see [Run the parity check](../../how-to/run-the-parity-check.md)).

"Delay" is the sum of delays: total cost minus the sum of every agent's shortest distance.
Lower is better.

## Same number of iterations: the algorithm test

Every run of a map is judged after the same number of iterations: the fewest any run of that map
reached. The interval is a 95 % bootstrap interval of the mean relative difference over the
8 scenarios (each averaged over 3 seeds). "Seed spread" is how much one program's own results
vary between seeds on the same scenario (coefficient of variation, reference / ours).

| Map | Agents | Iterations | Reference delay | Our delay | Ours vs reference [95 % interval] | Seed spread |
|---|---|---|---|---|---|---|
| empty-32-32 | 300 | 16280 | 499 | 487 | -2.5 % [-5.3, +0.4] | 6 % / 4 % |
| ost003d | 400 | 1126 | 3727 | 3712 | -0.3 % [-4.9, +3.8] | 7 % / 10 % |
| random-32-32-20 | 150 | 7099 | 387 | 394 | +2.0 % [-1.5, +5.5] | 6 % / 6 % |
| warehouse-10-20-10-2-1 | 250 | 829 | 912 | 947 | +3.1 % [-3.5, +10.4] | 16 % / 13 % |
| **All 32 instances** | | | | | **+0.6 % [-1.8, +3.1]** | |

Every interval contains 0, so no map shows a real difference. Each map's gap is also smaller
than the run-to-run spread of the reference program itself. One map alone (ost003d) already
fits within ±5 %. The others need more scenarios to narrow their intervals that far, and the
pooled test over all 32 instances does.

## Same time limit (60 s): algorithm plus speed

| Map | First plan, reference | First plan, ours | Reference at 60 s | Ours at 60 s | Ours vs reference [95 % interval] | Iterations per second (reference / ours) |
|---|---|---|---|---|---|---|
| empty-32-32 | 2369 | 2436 | 480 | 420 | -12.7 % [-17.7, -8.4] | 362 / 1009 |
| ost003d | 13527 | 14297 | 3196 | 1744 | -45.9 % [-51.7, -39.6] | 26 / 79 |
| random-32-32-20 | 1010 | 1026 | 377 | 362 | -3.5 % [-6.7, -0.5] | 243 / 706 |
| warehouse-10-20-10-2-1 | 4632 | 4591 | 653 | 545 | -13.9 % [-21.6, -6.5] | 46 / 126 |

The gap here comes from speed, not from a different method. The reference program was built
with MSVC on Windows, so on the authors' Linux setup it may run faster than it did here.

![Delay over time (left) and over iterations (right), median and interquartile range](parity.png)

## Remaining small difference

On ost003d our first plan is about 6 % worse than the reference program's (14297 vs 13527).
Both use prioritized planning with a random order. The reference program takes much longer to
build its first plan there (about 3 s against 0.5 s), probably because more of its first
orders fail and it keeps trying. The gap is gone after about 100 iterations (right-hand plot).

## Files

- [`runs.csv`](runs.csv): one row per run (first and final cost, lower bound, iterations).
- [`checkpoints.csv`](checkpoints.csv): delay of every run at fixed times and iteration counts.
- [`summary.csv`](summary.csv): the per-map numbers above.
- The full improvement curves (`curves.csv`, 4 MB) are not stored here. Re-run the command
  above to get them.
