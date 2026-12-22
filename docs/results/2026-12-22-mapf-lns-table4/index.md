# MAPF-LNS paper benchmark (Table 4), 22 December 2026

**Result: starting from the same first plan as the paper, our engine matches or beats the
published MAPF-LNS numbers on all 28 rows.** The authors' own program, run here with the paper's
settings, reproduces the paper's first-plan numbers almost to the unit, so the setup is the
same as theirs. Our engine now starts from the paper's first-plan solver for each row, taken
from the original code, and then runs its own repair loop.

- **Where the gain comes from:** our repair loop gets through about 2.5 to 4 times as many
  repair steps per second as the reference program on the same machine. After the same number
  of repair steps, the two are level: +2.2 % [+1.0 %, +3.4 %] over all rows.
- **Unsolved:** 3 of the 700 scenario runs have no first plan: 1 on empty-32-32 with 450
  agents and 2 on random-32-32-20 with 250. These are failures of the original PPS solver, and
  the reference program fails on the same 3 scenarios.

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
  - the row's first-plan solver (Table 1, column "In": EECBS with suboptimality factor 2, PPS
    or PP);
  - PP repairs, adaptive LNS, and a 60 s limit that includes the first plan;
  - one run per instance.
- **Programs:**
  - the authors' reference program (`third_party/mapf_lns`, commit `95785de`), built locally
    with MSVC;
  - our engine in MAPF-LNS mode (`ours_init: same`). Its first plan comes from the original
    code's solver for that row, compiled unchanged from the submodule into the optional
    `rail_recovery._mapf_lns` module, and run in a child process; our engine then repairs it.
    Building that module needs `-Ccmake.define.RAIL_WITH_MAPF_LNS=ON`, and a build with it is
    for non-commercial use only (see `THIRD_PARTY_NOTICES.md`).
- **Machine:** Intel Core Ultra 7 155H, Windows 11, 12 worker processes. The paper used an
  Intel Xeon 8260 on Ubuntu, one run at a time.
- **Runs:** 28 rows × 25 scenarios × 2 programs = 1,400. The first run (our engine starting
  from its own PP plan on every row) is kept as the "ours, PP start" column. The 18 EECBS and PPS
  rows were then re-run for our engine with the paper's first-plan solver; the PP rows did not
  change.
- **Command:** `python scripts/run_parity.py --config configs/parity/paper_table4.yaml --out results/parity/table4`.
- **Rules applied to the data:**
  - **Sleep:** the PC slept once during the first run. The 22 runs in progress at that moment
    were redone.
  - **Failed first plans:** a run whose first plan failed, or took longer than the 60 s limit,
    counts as "unsolved".

"Delay" is the sum of delays: the sum of costs minus the sum of every agent's shortest-path
distance. Lower is better. "Subopt" is the paper's suboptimality bound: the sum of costs
divided by the sum of distances.

## Paper vs reference program vs ours

Final delay after 60 s, averaged over the solved scenarios.

| Map | Agents | N | First plan | Paper | Reference on this PC | Ours, PP start | Ours, paper's start | Subopt paper / ref / ours | Repair steps per s (ref / ours) |
|---|---|---|---|---|---|---|---|---|---|
| empty-8-8 | 16 | 16 | EECBS | 3 | 2.5 | 2.5 | **2.5** | 1.03 / 1.034 / 1.034 | 3,491 / 4,141 |
| empty-8-8 | 24 | 16 | EECBS | 11 | 10.4 | 10.4 | **10.5** | 1.09 / 1.091 / 1.091 | 3,421 / 6,133 |
| empty-8-8 | 32 | 16 | EECBS | 25 | 25.0 | 25.3 | **25.2** | 1.16 / 1.163 / 1.164 | 2,718 / 5,231 |
| empty-32-32 | 300 | 8 | EECBS | 367 | 385 | 412 | **356** | 1.06 / 1.060 / 1.056 | 262 / 727 |
| empty-32-32 | 350 | 8 | EECBS | 743 | 773 | 881 | **717** | 1.10 / 1.104 / 1.096 | 180 / 451 |
| empty-32-32 | 400 | 8 | EECBS | 1,374 | 1,502 | 1,936 (3 unsolved) | **1,307** | 1.16 / 1.177 / 1.154 | 118 / 329 |
| empty-32-32 | 450 | 4 | PPS | 5,121 | 6,590 (1 unsolved) | unsolved | **3,691 (1 unsolved)** | 1.54 / 1.688 / 1.386 | 147 / 477 |
| empty-32-32 | 500 | 4 | PPS | 33,554 | 36,063 | unsolved | **14,524** | 4.16 / 4.396 / 2.369 | 43 / 179 |
| random-32-32-20 | 50 | 16 | EECBS | 24 | 24.3 | 24.2 | **24.2** | 1.02 / 1.022 / 1.022 | 515 / 1,203 |
| random-32-32-20 | 100 | 16 | EECBS | 130 | 129 | 126 | **125** | 1.06 / 1.059 / 1.057 | 200 / 552 |
| random-32-32-20 | 150 | 16 | EECBS | 346 | 357 | 340 | **332** | 1.10 / 1.107 / 1.100 | 95 / 279 |
| random-32-32-20 | 200 | 8 | EECBS | 792 | 831 | 881 | **775** | 1.18 / 1.187 / 1.174 | 102 / 295 |
| random-32-32-20 | 250 | 4 | PPS | 3,390 | 3,551 (2 unsolved) | unsolved | **1,783 (2 unsolved)** | 1.60 / 1.645 / 1.322 | 136 / 473 |
| warehouse-10-20-10-2-1 | 150 | 16 | EECBS | 124 | 115 | 118 | **113** | 1.01 / 1.009 / 1.009 | 52 / 137 |
| warehouse-10-20-10-2-1 | 200 | 16 | EECBS | 266 | 261 | 265 | **249** | 1.02 / 1.016 / 1.015 | 27 / 74 |
| warehouse-10-20-10-2-1 | 250 | 8 | PPS | 635 | 595 | 523 | **506** | 1.03 / 1.030 / 1.025 | 39 / 109 |
| warehouse-10-20-10-2-1 | 300 | 8 | PPS | 1,400 | 1,199 | 1,030 | **904** | 1.06 / 1.050 / 1.038 | 27 / 76 |
| warehouse-10-20-10-2-1 | 350 | 4 | PPS | 3,979 | 3,201 | 2,499 (4 unsolved) | **2,257** | 1.14 / 1.114 / 1.081 | 39 / 117 |
| ost003d | 100 | 8 | PP | 37 | 38.4 | 37.1 | **37.1** | 1.00 / 1.003 / 1.002 | 81 / 189 |
| ost003d | 200 | 4 | PP | 346 | 342 | 265 | **265** | 1.01 / 1.011 / 1.009 | 85 / 217 |
| ost003d | 300 | 8 | PP | 1,098 | 1,133 | 578 | **578** | 1.02 / 1.025 / 1.013 | 31 / 86 |
| ost003d | 400 | 8 | PP | 2,427 | 3,695 | 1,906 | **1,906** | 1.04 / 1.060 / 1.031 | 20 / 60 |
| ost003d | 500 | 8 | PP | 8,223 | 9,868 | 5,422 | **5,422** | 1.11 / 1.129 / 1.071 | 9 / 34 |
| den520d | 500 | 8 | PP | 869 | 1,464 | 673 | **673** | 1.01 / 1.017 / 1.008 | 33 / 83 |
| den520d | 600 | 8 | PP | 2,034 | 3,061 | 1,430 | **1,430** | 1.02 / 1.029 / 1.014 | 29 / 70 |
| den520d | 700 | 16 | PP | 4,473 | 6,818 | 3,230 | **3,230** | 1.04 / 1.056 / 1.027 | 11 / 29 |
| den520d | 800 | 8 | PP | 7,408 | 10,057 | 5,144 | **5,144** | 1.05 / 1.073 / 1.037 | 21 / 56 |
| den520d | 900 | 16 | PP | 12,186 | 14,991 (1 unsolved) | 8,158 | **8,158** | 1.08 / 1.096 / 1.052 | 7 / 23 |

The full numbers are in [four_way.csv](four_way.csv), [paper_comparison.csv](paper_comparison.csv),
[runs.csv](runs.csv) and, for the PP-start run, [runs_pp_start.csv](runs_pp_start.csv).

## What the table shows

1. **The setup is the paper's.** The reference program's first plans match the published ones
   closely, for example 1,513 vs 1,515, 13,142 vs 13,199 and 31,931 vs 31,888.
2. **The start is the same.** On every EECBS and PPS row, our engine's first plan is exactly
   the reference program's (for example 1,512.9 on empty-32-32 with 300 agents, for both).
3. **Ours matches or beats the paper on every row.** On the smallest rows (empty-8-8,
   random-32-32-20 with 50 agents, ost003d with 100) the two are level. Everywhere else ours is
   lower, by up to 57 % (empty-32-32 with 500 agents: 14,524 vs 33,554). Against the reference
   program on this PC, scenario by scenario, ours wins on at least 24 of 25 scenarios on 14 of
   the 28 rows, mostly the crowded ones.
4. **The gain comes from more repair steps per second, not a different method.** Our loop runs
   about 2.5 to 4 times as many repair steps per second. After the same number of steps the two
   programs are level (next section).
5. **Our machine is slower than the paper's.** On the large maps, the reference program ends
   20 % to 70 % above the paper, because it gets through fewer repair steps in 60 s. This is a
   machine effect, not a setup difference.
6. **3 scenarios are unsolved**, all by the original PPS solver, which stops without a plan
   (a time-out or an internal error): 1 on empty-32-32 with 450 agents and 2 on random-32-32-20 with 250. The
   reference program misses the same 3, plus 1 on den520d with 900 agents, which our PP start
   solves.

## Same start, same number of repair steps

With the same first plan on every row, the fair test is the delay after the same number of
repair steps. Over all 28 rows ours differs from the reference program by +2.2 %
[+1.0 %, +3.4 %] (95 % interval), inside the ±5 % band we count as a match. Per row, 13 rows
match, 12 are inconclusive (wide intervals) and 3 are slightly higher for ours (empty-8-8 with 32
agents +2.6 %, ost003d with 300 and 500 agents +8.6 % and +5.3 %). See
[summary.csv](summary.csv) and [checkpoints.csv](checkpoints.csv). The earlier
[parity check](../2026-12-21-mapf-lns-parity/index.md) gives the same answer with a PP start:
+0.6 % [−1.8 %, +3.1 %].

## Our own first-plan solvers

Without the optional module, our engine can start from its own PP, or from its own Push and
Swap (`InitialSolution.PUSH_AND_SWAP`), adapted from Okumura's MIT-licensed PPS code in
MAPF-LNS. Its first plans are close to the original's, for example 40,038 vs 40,412 on
empty-32-32 with 450 agents (scenario 1). There is no EECBS of our own; the "Ours, PP start"
column shows what that costs on the open maps.
