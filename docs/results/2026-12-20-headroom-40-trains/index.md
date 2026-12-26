# Headroom check v0.2 (batch 1)

Branch `headroom-check-v0.2` (local only). Hardware: Intel Core Ultra 7 155H with 16 cores
(6 fast performance cores and 10 slow efficiency cores) and 22 threads. 16 worker processes
were used, one per core, so each run could land on a fast or a slow core.

Setup, fixed before running: 50 fresh scenarios (configs/scenarios/baseline.yaml, 40 trains,
40x40, seeds 4000-4049, none needed a retry; on average 39.3 active trains and an initial delay
of 746.6). Solver: delay_based neighbourhood, random replanning order. The search seed is the
solver seed plus the scenario index, as in run 1.

Run time: A took 74.2 min (20:37-21:51), B 18 s, C 51.0 min (21:52-22:43) and the analysis
under a minute. Total about 2 h 06 min.

## 1. Honest headroom (leave-one-seed-out, choice among 8/16/32, against size 16)

| budget | mean rel. gain | 95% CI | gain of totals | folds not 16 | pass |
|---|---|---|---|---|---|
| 1 s | +2.44% | [+0.62, +4.41] | +5.18% | 47% | yes |
| 5 s | -0.88% | [-1.83, +0.11] | -0.33% | 34% | **no** |
| 10 s | -0.16% | [-0.90, +0.62] | +0.29% | 28% | **no** |
| 15 s | -0.14% | [-0.94, +0.66] | +0.53% | 28% | no |
| 20 s | -0.11% | [-0.82, +0.61] | +0.30% | 27% | no |
| 30 s | +0.28% | [-0.38, +0.93] | +0.59% | 30% | no |
| 60 s | -0.05% | [-0.68, +0.57] | +0.17% | 30% | no |

**Pass rule (at least +1.5% at 5 s and at 10 s, with the CI lower bound above 0): FAILED.**
For context, the in-sample oracle (best size per scenario and seed, not honest) gains
+5.9% at 1 s, +2.7% at 5 s, +2.1% at 10 s and +1.8% at 60 s. Most of that is seed noise that
cannot be predicted.

## 2. Gap to the lower bound

The lower bound is 0 for every scenario. Each of the 1,967 active trains was planned alone
(all other trains removed) with the existing space-time planner from its state at the
disruption. Its delay was always 0, because `total_delay` already measures each train against
exactly this alone-on-the-network shortest-path arrival (the solver's free-flow arrival). So
the ratio g16/LB is infinite and (g16-LB)/g16 = 100% at every budget, and size 16 is never
within 2% of the bound (it never reaches 0 delay). This bound cannot tell how close size 16 is
to optimal. Size 16 still has 5.4-6.9 delay steps per active train (213.7-270.6 in total),
which is 29-36% of the initial delay.

| budget | mean g16 | per active train | share of initial delay |
|---|---|---|---|
| 1 s | 270.6 | 6.89 | 35.8% |
| 5 s | 232.0 | 5.90 | 31.0% |
| 10 s | 222.7 | 5.67 | 29.8% |
| 30 s | 216.7 | 5.51 | 29.0% |
| 60 s | 213.7 | 5.44 | 28.7% |

## 3. Equal-CPU portfolio (best of k simultaneous size-16 runs at T against one run at k x T)

| k | T | one run at | portfolio | single kT | mean rel. gain | 95% CI | gain of totals |
|---|---|---|---|---|---|---|---|
| 2 | 5 s | 10 s | 222.5 | 222.7 | -0.56% | [-1.91, +0.72] | +0.10% |
| 2 | 10 s | 20 s | 215.8 | 218.6 | +0.51% | [-0.72, +1.76] | +1.26% |
| 3 | 5 s | 15 s | 222.9 | 220.1 | -1.22% | [-2.77, +0.34] | -1.27% |
| 3 | 10 s | 30 s | 216.0 | 216.7 | +0.26% | [-0.96, +1.54] | +0.36% |

No significant gain. At equal CPU, a portfolio is about as good as one longer run. The members
of each portfolio started within 20 ms of each other (they waited at a barrier). They did about
2,800 iterations per 10 s, close to part A's single runs.

## 4. Wins and seed spread

| budget | runs won by g8 / g16 / g32 | scenarios won (mean of 5 seeds) | mean delay g8 / g16 / g32 | g16 seed rel. SD |
|---|---|---|---|---|
| 1 s | 48% / 48% / 4% | 48% / 52% / 0% | 263.6 / 270.6 / 363.9 | 8.9% |
| 5 s | 39% / 57% / 5% | 32% / 68% / 0% | 240.3 / 232.0 / 311.4 | 6.4% |
| 10 s | 35% / 61% / 4% | 29% / 71% / 0% | 234.2 / 222.7 / 295.4 | 5.4% |
| 30 s | 35% / 59% / 6% | 28% / 70% / 2% | 226.5 / 216.7 / 266.4 | 4.3% |
| 60 s | 34% / 60% / 6% | 27% / 67% / 6% | 222.9 / 213.7 / 254.4 | 4.3% |

Seed-to-seed spread of size 16 (5-9%) is larger than any honest gain from choosing the size.

## Deviations from the plan

- B: the bound as specified is identically 0 (see section 2), so analysis 2 is degenerate.
  Absolute delay per train and the share of initial delay are reported instead.
- Iterations: only the total over each 60 s run is recorded (mean 37.6k for g8, 18.4k for g16
  and 12.6k for g32). The anytime curve stores the iteration only at improvements, so the
  iterations at 1/5/10/30 s are not exact.
- Gains use max(reference, 1) as denominator. No size-16 result was 0, so this had no effect.
- In leave-one-seed-out, ties go to size 16 (then the smaller size).
- C reference: the single run at k x T is the mean of the 5 part-A seeds for that scenario. The
  portfolio value is the mean over its 3 replicates. Seeds for C: k=2 used 10-15, k=3 used 20-28.
- A and C ran under the same load (15-16 concurrent processes).
- A took 74 min instead of about 50 (slow cores). C took 51 min because each wave starts fresh
  processes (about 40 s of start-up on Windows for a 10 s run).
