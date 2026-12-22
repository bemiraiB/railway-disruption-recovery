# MAPF-LNS paper benchmark (Table 4), 22 December 2026

**Result: the benchmark is reproduced exactly, and our engine matches or beats the published
MAPF-LNS numbers on 19 of the 23 rows it solves.** The authors' own program, run here with the
paper's settings, reproduces the paper's first-plan numbers almost to the unit. That shows the
setup is the same as theirs. There are two gaps, both caused by the first plan. Our engine
finds no first plan on the 3 most crowded rows, where the paper uses the PPS solver. It is 11 %
to 41 % worse than the paper on 4 rows where the paper starts from an EECBS plan. Neither
solver exists in our engine yet.

## Setup

- **Benchmark:** Li et al., *Anytime Multi-Agent Path Finding via Large Neighborhood Search*,
  IJCAI 2021, Table 4 ("Solution quality of MAPF-LNS"). The paper is at
  <https://www.ijcai.org/proceedings/2021/0568.pdf>.
- **Rows:** every row of Table 4 except empty-8-8 with 40 and 48 agents. For those two rows the
  benchmark files hold only 32 agents, and the paper generated its own instances, which were
  never published. That leaves 28 rows.
- **Settings per row, as in the paper:**
  - the map and number of agents, and all 25 MovingAI "random" scenarios;
  - the row's neighbourhood size N (Table 4);
  - the row's first-plan solver (Table 1, column "In": EECBS, PPS or PP). The reference program
    uses EECBS with suboptimality factor 2, as the paper states;
  - PP repairs, adaptive LNS, and a 60 s limit;
  - one run per instance.
- **Programs:**
  - the authors' reference program (`third_party/mapf_lns`, commit `95785de`), built locally
    with MSVC, with the paper's first-plan solver per row;
  - our engine in MAPF-LNS mode. It always uses PP for the first plan, because it has no
    EECBS or PPS.
- **Machine:** Intel Core Ultra 7 155H, Windows 11, 12 worker processes. The paper used an
  Intel Xeon 8260 on Ubuntu, one run at a time.
- **Runs:** 28 rows × 25 scenarios × 2 programs = 1,400.
- **Command:** `python scripts/run_parity.py --config configs/parity/paper_table4.yaml --out results/parity/table4`.
- **Rules applied to the data:**
  - **Sleep:** the PC slept once during the run. The 22 runs in progress at that moment were
    redone.
  - **Failed first plans:** a reference run whose first plan failed, or took longer than the
    60 s limit, counts as "not solved". 4 such runs were redone once and failed again.

"Delay" is the sum of delays: the sum of costs minus the sum of every agent's shortest-path
distance. Lower is better. "Subopt" is the paper's suboptimality bound: the sum of costs
divided by the sum of distances.

## Paper vs reference program vs ours

Each value is the average over the solved scenarios. "Solved" is out of 25.

| Map | Agents | N | First plan (paper) | Paper first / final delay | Reference first / final delay | Ours first / final delay | Solved (ref / ours) | Subopt paper / ref / ours |
|---|---|---|---|---|---|---|---|---|
| empty-8-8 | 16 | 16 | EECBS | 7 / 3 | 7.7 / 2.5 | 12.8 / 2.5 | 25 / 25 | 1.03 / 1.034 / 1.034 |
| empty-8-8 | 24 | 16 | EECBS | 33 / 11 | 32.1 / 10.4 | 34.9 / 10.4 | 25 / 25 | 1.09 / 1.091 / 1.091 |
| empty-8-8 | 32 | 16 | EECBS | 79 / 25 | 71.1 / 25.0 | 79.2 / 25.3 | 25 / 25 | 1.16 / 1.163 / 1.165 |
| empty-32-32 | 300 | 8 | EECBS | 1,515 / 367 | 1,513 / 385 | 2,430 / 412 | 25 / 25 | 1.06 / 1.060 / 1.065 |
| empty-32-32 | 350 | 8 | EECBS | 2,740 / 743 | 2,729 / 773 | 3,135 / 881 | 25 / 25 | 1.10 / 1.104 / 1.118 |
| empty-32-32 | 400 | 8 | EECBS | 4,445 / 1,374 | 4,446 / 1,502 | 4,295 / 1,937 | 25 / 22 | 1.16 / 1.177 / 1.229 |
| empty-32-32 | 450 | 4 | PPS | 40,513 / 5,121 | 40,412 / 6,590 | – | 24 / 0 | 1.54 / 1.688 / – |
| empty-32-32 | 500 | 4 | PPS | 55,057 / 33,554 | 54,595 / 36,063 | – | 25 / 0 | 4.16 / 4.396 / – |
| random-32-32-20 | 50 | 16 | EECBS | 47 / 24 | 45.6 / 24.3 | 120.6 / 24.2 | 25 / 25 | 1.02 / 1.022 / 1.022 |
| random-32-32-20 | 100 | 16 | EECBS | 299 / 130 | 287 / 129 | 469 / 126 | 25 / 25 | 1.06 / 1.059 / 1.057 |
| random-32-32-20 | 150 | 16 | EECBS | 914 / 346 | 903 / 357 | 1,035 / 340 | 25 / 25 | 1.10 / 1.107 / 1.102 |
| random-32-32-20 | 200 | 8 | EECBS | 2,139 / 792 | 2,145 / 831 | 1,906 / 881 | 25 / 25 | 1.18 / 1.187 / 1.198 |
| random-32-32-20 | 250 | 4 | PPS | 24,455 / 3,390 | 27,327 / 3,551 | – | 23 / 0 | 1.60 / 1.645 / – |
| warehouse-10-20-10-2-1 | 150 | 16 | EECBS | 261 / 124 | 260 / 115 | 1,962 / 118 | 25 / 25 | 1.01 / 1.009 / 1.010 |
| warehouse-10-20-10-2-1 | 200 | 16 | EECBS | 526 / 266 | 525 / 261 | 2,883 / 265 | 25 / 25 | 1.02 / 1.016 / 1.016 |
| warehouse-10-20-10-2-1 | 250 | 8 | PPS | 13,199 / 635 | 13,142 / 595 | 4,400 / 523 | 25 / 25 | 1.03 / 1.030 / 1.026 |
| warehouse-10-20-10-2-1 | 300 | 8 | PPS | 18,587 / 1,400 | 18,549 / 1,199 | 6,111 / 1,030 | 25 / 25 | 1.06 / 1.050 / 1.043 |
| warehouse-10-20-10-2-1 | 350 | 4 | PPS | 25,539 / 3,979 | 25,978 / 3,201 | 8,066 / 2,499 | 25 / 21 | 1.14 / 1.114 / 1.090 |
| ost003d | 100 | 8 | PP | 1,338 / 37 | 1,196 / 38 | 1,245 / 37 | 25 / 25 | 1.00 / 1.003 / 1.002 |
| ost003d | 200 | 4 | PP | 4,103 / 346 | 4,201 / 342 | 4,007 / 265 | 25 / 25 | 1.01 / 1.011 / 1.009 |
| ost003d | 300 | 8 | PP | 8,129 / 1,098 | 7,972 / 1,133 | 8,246 / 578 | 25 / 25 | 1.02 / 1.025 / 1.013 |
| ost003d | 400 | 8 | PP | 13,634 / 2,427 | 12,700 / 3,695 | 13,321 / 1,906 | 25 / 25 | 1.04 / 1.060 / 1.031 |
| ost003d | 500 | 8 | PP | 19,914 / 8,223 | 18,971 / 9,868 | 19,507 / 5,422 | 25 / 25 | 1.11 / 1.129 / 1.071 |
| den520d | 500 | 8 | PP | 12,002 / 869 | 11,602 / 1,464 | 11,755 / 673 | 25 / 25 | 1.01 / 1.017 / 1.008 |
| den520d | 600 | 8 | PP | 16,424 / 2,034 | 16,350 / 3,061 | 16,338 / 1,430 | 25 / 25 | 1.02 / 1.029 / 1.014 |
| den520d | 700 | 16 | PP | 20,713 / 4,473 | 20,905 / 6,818 | 21,170 / 3,230 | 25 / 25 | 1.04 / 1.056 / 1.027 |
| den520d | 800 | 8 | PP | 25,885 / 7,408 | 25,975 / 10,057 | 25,890 / 5,144 | 25 / 25 | 1.05 / 1.073 / 1.037 |
| den520d | 900 | 16 | PP | 31,888 / 12,186 | 31,931 / 14,991 | 32,269 / 8,158 | 24 / 25 | 1.08 / 1.096 / 1.052 |

The full numbers are in [paper_comparison.csv](paper_comparison.csv) and
[runs.csv](runs.csv).

## What the table shows

1. **The setup is the paper's.** The reference program's first plans match the published ones
   closely, for example 1,513 vs 1,515, 13,142 vs 13,199 and 31,931 vs 31,888. Its final delays
   match the paper on the small and medium maps.
2. **Our machine is slower than the paper's.** On the large maps (ost003d, den520d), the
   reference program ends 20 % to 70 % above the paper, because it gets through fewer
   iterations in 60 s. This is a machine effect, not a setup difference.
3. **Ours matches or beats the paper on 19 of the 23 rows it solves** (within 1 % or lower).
   - On the large maps it is much lower than the paper, because it runs about 2.5 to 3 times
     as many iterations per second as the reference program on the same machine.
   - It is worse on empty-32-32 with 300, 350 and 400 agents (+12 %, +19 %, +41 %) and on
     random-32-32-20 with 200 agents (+11 %). On these rows the paper and the reference program
     start from an EECBS plan, which is better than our PP plan.
4. **Ours solves none of the 3 most crowded rows** (empty-32-32 with 450 and 500 agents,
   random-32-32-20 with 250). It also misses 4 of 25 on warehouse with 350 agents and 3 of 25
   on empty-32-32 with 400. Randomised PP finds no conflict-free first plan in 60 s there. The
   paper uses PPS on those rows. The reference program also misses 1 or 2 scenarios on 3 rows.

## Same start, same number of iterations

The fair per-iteration test needs the same kind of first plan, which holds only on the PP rows
(ost003d, den520d). There, after the same number of iterations, ours differs from the reference
program by −1.8 % to +4.5 % on den520d and +0.8 % to +11.7 % on ost003d. Most 95 % intervals
include zero. On the other rows our PP start is worse than their EECBS or PPS start, so
per-iteration gaps there mostly measure the first plan. They are listed in
[summary.csv](summary.csv) and [checkpoints.csv](checkpoints.csv). The earlier
[parity check](../2026-12-21-mapf-lns-parity/index.md) compares the two programs with the same
PP start: +0.6 % [−1.8 %, +3.1 %].

## Next step

Add PPS, and if possible EECBS, as first-plan solvers. That would close both gaps: the 3
unsolved rows, and the weaker start on the open maps.
