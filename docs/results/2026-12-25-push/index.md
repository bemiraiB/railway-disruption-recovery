# Safe-mix against PUSH, 25 December 2026

**Verdict: pass on our maps, a small lead on public cases.** With 400 trains and 10 s, safe-mix leaves
62.4 % less added lateness than PUSH adapted to trains (95 % interval 57.6 to 66.9 % less), better on 30 of 30
maps. On the public railway cases it leaves 1.3 % less. The [rule](pass-rule.md) was fixed before the runs.

| Rule | Result |
|---|---|
| 1. Every plan valid, no run over 10.5 s | pass: 810 of 810 valid, longest 10.01 s |
| 2. At least 20 % less than PUSH with 400 trains | pass: 62.4 % less |
| 3. Less than safe-mix with PUSH as its repeated step | pass: 10.7 % less |

## Added lateness on our maps

Mean over 30 maps, three solver seeds, 5 trains broken down for 100 steps, 10 s. The change is safe-mix
against that method (geometric mean per map, 95 % interval).

| Method | 400 trains | Safe-mix against it | 200 trains | Safe-mix against it |
|---|---|---|---|---|
| **Safe-mix** | **3,428** | | **3,785** | |
| Safe-mix with the PUSH step | 3,875 | -10.7 % (-14.2 to -7.4) | 3,846 | -2.3 % (-4.1 to -0.6) |
| MAPF-LNS2 | 5,456 | -33.7 % (-40.0 to -27.7) | 4,488 | -15.2 % (-19.0 to -11.6) |
| PUSH, best practice settings | 8,793 | -62.4 % (-66.9 to -57.6) | 4,243 | -12.9 % (-17.2 to -8.1) |
| PUSH, settings of the paper | 9,017 | -63.6 % (-67.7 to -59.1) | not run | |

*   Most of the gap to PUSH comes from the start. PUSH needs a valid plan to start from, which is the
    slow safe plan. Given the start of safe-mix, it comes within 10.7 %.
*   MAPF-LNS2 still had clashes at half of the time in 10 of 90 runs with 400 trains and in 26 of 90 with 200.

## Public railway cases

15 DISPLIB networks (171 to 505 trains), 45 problems with new delays, three solver seeds, 1,215 runs, all
valid by DISPLIB's program. Total lateness, safe-mix against each method:

| Method | 10 s | Networks where safe-mix is better | 1 s |
|---|---|---|---|
| MAPF-LNS | -3.2 % (-4.2 to -2.2) | 15 of 15 | -9.0 % (-12.0 to -6.1) |
| MAPF-LNS2 | -0.9 % (-1.4 to -0.5) | 13 of 15 | -4.1 % (-5.7 to -2.7) |
| PUSH | -1.3 % (-1.9 to -0.7) | 12 of 15 | -0.1 % (-1.2 to 1.0), a tie |
| Safe-mix with the PUSH step | **+0.7 % (0.2 to 1.3)**, safe-mix is worse | 3 of 15 | not run |

## What may be claimed

*   Safe-mix as a whole leaves less lateness than MAPF-LNS2 and than PUSH adapted to trains, on both test sets.
*   The gain on public cases is about 1 %, not 34 or 62 %.
*   The repeated step beats the PUSH step on our maps and loses to it on the public cases, so it is
    not a general gain over PUSH.
*   Pushing several trains and falling back to a safe route are not new parts: MD-PIBT
    (arXiv 2603.23405) does both for robots. The combination for trains is what remains.

## What to keep in mind

*   PUSH is our adaptation. The original plans short windows for robots that keep getting new goals. Ours
    plans whole routes for one repair and uses our fast route search.
*   The 60 maps are those of the [safe-mix test](../2026-12-24-safe-mix/index.md). Safe-mix has not changed since.
*   All maps come from one generator, and the timetables were improved with our own method.
*   The DISPLIB networks were seen before. The delays are new and ours.
*   MD-PIBT, the closest method, has not been run.

Data: `runs.csv` in this folder.
