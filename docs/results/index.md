# Register of experiments

Every experiment of the project, in the order it was run, whether it passed or failed. **Pass** and **fail** refer to a
pass rule that was written before the runs. A dash means that there was no pass rule. Times and dates are in IST.

| # | Date | Question | Runs | Verdict | Main number |
|---|---|---|---|---|---|
| 1 | 20 Dec | [Does the learned controller beat the best fixed setting?](2026-12-20-full-run/index.md) | 50 scenarios | **Fail** | 1.25 % worse under 30 s |
| 2 | 20 Dec | [Does choosing the group size help, 40 trains?](2026-12-20-headroom-40-trains/index.md) | 750 | **Fail** | -0.9 % at 5 s, -0.2 % at 10 s |
| 3 | 20 Dec | [Is the controller's headroom real?](2026-12-20-controller-reanalysis/index.md) | saved data | - | luck explains as much |
| 4 | 21 Dec | [Does our engine behave like MAPF-LNS?](2026-12-21-mapf-lns-parity/index.md) | 192 | Yes, inside ±5 % | +0.6 % (-1.8 to +3.1) |
| 5 | 22 Dec | [Do we reach the paper's Table 4?](2026-12-22-mapf-lns-table4/index.md) | 1,400 | - | level or better on 28 of 28 rows |
| 6 | 22 Dec | [Does choosing the group size help, 200 to 400 trains?](2026-12-22-headroom-large/index.md) | 540 | **Fail** | -0.6 % to +0.2 % |
| 7 | 22 Dec | [Does choosing the replanning order help?](2026-12-22-replan-order/index.md) | 960 | **Fail** | -2.2 % and -1.3 % |
| 8 | 23 Dec | [MAPF-ARP against MAPF-LNS on trains](2026-12-23-mapf-arp-trains/index.md) | 960 | Pass, [flawed measure](#the-flaw-found-on-24-december) | not a recovery result |
| 9 | 23 Dec | [Faster clash repair](2026-12-23-mapf-arp-repair/index.md) | 1,080 | Pass, [flawed measure](#the-flaw-found-on-24-december) | not a recovery result |
| 10 | 23 Dec | [MAPF-ARP on public railway cases](2026-12-23-displib/index.md) | 495 | Pass | 3.5 % less than MAPF-LNS with 3 times the time |
| 11 | 23 Dec | [Train-order search on public cases](2026-12-23-displib-order/index.md) | 798 | Pass | 24.9 % and 1.6 % less than without |
| 12 | 24 Dec | [Train-order search in the simulator](2026-12-23-train-order/index.md) | 684 | **Fail** | -2.1 % (-5.9 to +1.1) |
| 13 | 24 Dec | [Is recovery measured fairly?](2026-12-24-recovery-measure/index.md) | prototype | - | no, see below |
| 14 | 24 Dec | [Safe-mix after breakdowns, simulator](2026-12-24-safe-mix/index.md) | 2,520 + 1,080 | Pass | 35.5 % less than MAPF-LNS2 |
| 15 | 25 Dec | [Safe-mix on public cases](2026-12-24-safe-mix-displib/index.md) | 540 | Pass | 2.7 % less than MAPF-LNS |
| 16 | 25 Dec | [Safe-mix against PUSH, simulator](2026-12-25-push/index.md) | 810 | Pass | 62.4 % less, 400 trains |
| 17 | 25 Dec | [MAPF-LNS2 and PUSH on public cases](2026-12-25-push-displib/index.md) | 1,215 | Pass | 0.9 % and 1.3 % less |
| 18 | 25 Dec | [Safe-mix on 9 Indian lines](2026-12-25-indian-lines/index.md) | 864 | **Fail** | ties, 0.7 % worse than PUSH |
| 19 | 25 Dec | [Why did it fail there?](2026-12-25-indian-lines/index.md) | 1,296 and more | - | train order: the search cuts 6 % |
| 20 | 25 Dec | [SPRINT-Rail with the order search](2026-12-25-sprint-rail/index.md) | 1,452 | Railway rule pass, simulator rule **fail** | 3.2 to 4.8 % less; +1.5 and +4.4 % |
| 21 | 26 Dec | [Against a model of a controller's rules](2026-12-26-controller-rules/index.md) | 216 plans | - | 35.6 % less, almost all goods trains; replaced by test 22 |
| 22 | 26 Dec | [Train priority against the same rules, corrected](2026-12-26-train-priority/index.md) | 648 | Pass | 28.8 and 25.9 % less weighted lateness; level with rivals |
| 23 | 26 Dec | [All 112 DISPLIB cases against the best known scores](2026-12-26-displib-benchmark/index.md) | 896 | - | 3 wins, 55 ties, 54 losses at 60 s |
| 24 | 26 Dec | [Why is the version of 23 December better on Wabtec?](2026-12-26-wabtec-diagnosis/index.md) | 834 | - | its starting plan: -11.4 % |
| 25 | 27 Dec | [Is the demo's example typical?](2026-12-27-demo/index.md) | 76 breakdowns | - | median 39 % less than the better of doing nothing and the rules |

Percentages are lateness or delay; minus or "less" means that our method is better. Each page gives intervals, setup and limits.

## The flaw found on 24 December

Tests 1 to 9 and 12 count all delay in the plan, including delay the timetable had before the breakdown. In tests 8 and 9 our
method won mostly by improving a poor timetable. With a good timetable and only the added lateness counted, it
[ties with MAPF-LNS](2026-12-24-recovery-measure/index.md). The numbers stay on their pages, but they are not evidence
about recovery.

## The correction of 27 December

Tests 21 and 22 compare with a model of the controller's rules, which can be worse than not replanning at all. Against the better of the two,
the gain of test 22 on lines is [27.1 % instead of 28.8 %](2026-12-26-train-priority/index.md#correction-of-27-december-doing-nothing-can-beat-the-rules).
The networks don't change.

## How a test works

1.  The question, cases, score, rivals and pass rule go into `pass-rule.md` before any test run.
2.  Code and settings are frozen; `frozen.sha256` lists the hashes where that was done.
3.  Settings are tuned on other cases than those of the test.
4.  All methods get the same cases, one core, the same time and several solver seeds.
5.  A program that shares nothing with the solver checks each plan.
6.  Intervals are 95 % bootstrap intervals over maps, lines or networks, not over runs.
7.  The verdict is published either way, and the method is not tuned on test cases afterwards.

## Known gaps

*   Tests 1 to 7 have no `pass-rule.md`. Their rules are in the design documents, configs or scripts, as each page states.
*   In test 20, two source files were edited just after the freeze and before the runs they affect, one map could not be
    prepared and three runs of a rival were slow; its page has the details.
*   Test 23 has a protocol instead of a pass rule, and none of its cases is unseen. The checks of test 25 had no rule, and only their
    counts were kept.
*   The input problems of several tests are not published ([data and licences](../explanation/data-and-licences.md)), so
    those tests can be checked from their run tables but not repeated from this repository alone.
