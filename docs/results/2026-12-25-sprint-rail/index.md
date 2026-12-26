# SPRINT-Rail with the train-order stage, 25 December 2026

**Verdict: the railway rule holds, the simulator rule fails.** On 9 Indian lines SPRINT-Rail leaves 3.2 to
4.8 % less total lateness than each rival without an order search. On simulator maps it leaves more
lateness than its own earlier version. Under the stop rule the method is not changed any more.
The [rule](pass-rule.md) was fixed before the final problems were built. 1,452 runs, one core, 10 s each.

| Rule | Result |
|---|---|
| 1. Every plan valid, no run over 10.5 s | valid: 1,452 of 1,452. Time: held on the railway problems (longest 9.99 s); **not held in the simulator**, where 3 runs of the rival PUSH with handover took 11.2 to 13.1 s. The longest SPRINT-Rail run took 10.06 s |
| 2. Indian lines: at least 3 % less than each old method | **pass**: 3.2 %, 4.2 % and 4.8 % less |
| 3. Simulator: interval ends below +2 % against the version without the order search | **fail**: 200 trains +1.5 % (0.3 to 2.6), 400 trains +4.4 % (1.2 to 7.9) |
| 4. Rivals with the same handover (reported) | they tie or do about 1 % better on the Indian lines |

## Total lateness on the railway problems

Change of SPRINT-Rail against each method, average per line or network (95 % interval). Minus means that
SPRINT-Rail is better.

| Against | Indian lines (9) | Junction networks (6) | DISPLIB (15) | More spare time (15) |
|---|---|---|---|---|
| Earlier version, no order search | -5.2 % (-10.8 to -1.8) | -10.9 % (-17.5 to -4.3) | -2.9 % (-3.7 to -2.2) | -5.7 % (-9.8 to -2.2) |
| MAPF-LNS | -4.8 % (-10.3 to -1.6) | -9.6 % (-15.0 to -4.1) | -7.4 % (-9.0 to -5.8) | -4.6 % (-8.2 to -2.0) |
| MAPF-LNS2 | -4.2 % (-8.4 to -1.6) | -8.8 % (-13.3 to -3.4) | -4.7 % (-6.1 to -3.4) | -4.0 % (-6.2 to -2.1) |
| PUSH | -3.2 % (-7.6 to -0.6) | -8.2 % (-14.3 to -2.2) | -4.8 % (-6.3 to -3.4) | -1.8 % (-3.8 to 0.0) |
| MAPF-LNS + handover | +0.3 % (-0.1 to 0.7) | -1.0 % (-2.4 to 0.3) | -3.2 % (-4.1 to -2.3) | -0.1 % (-1.5 to 0.8) |
| MAPF-LNS2 + handover | +1.0 % (0.2 to 2.6) | +0.2 % (-1.2 to 1.2) | -1.5 % (-2.1 to -0.9) | +0.9 % (0.2 to 1.9) |
| PUSH + handover | +0.8 % (0.1 to 1.8) | -1.4 % (-4.5 to 1.4) | -2.1 % (-3.2 to -1.0) | +0.2 % (-0.9 to 1.3) |

The 3.2 to 4.8 % is the average per line. By total minutes over all lines it is 1.6 to 2.8 %.

## Added lateness in the simulator

| Against | 200 trains (14 maps) | 400 trains (15 maps) |
|---|---|---|
| Earlier version, no order search | +1.5 % (0.3 to 2.6) | +4.4 % (1.2 to 7.9) |
| MAPF-LNS2 + handover | -17.6 % (-23.3 to -12.5) | -42.0 % (-51.3 to -33.0) |
| PUSH + handover | -20.4 % (-29.0 to -10.1) | -71.4 % (-77.3 to -64.1) |

## What this means

*   On railway lines most of the avoidable lateness comes from the train order. The order search gives the gain,
    and the rivals gain as much from it.
*   The route repair of SPRINT-Rail is the better part in the simulator, not on the Indian lines.
*   The order search and the handover are known ideas. Neither is claimed as new.

## What to keep in mind

*   Goods trains, signals and breakdowns on the Indian lines are assumed; see the
    [first Indian test](../2026-12-25-indian-lines/index.md).
*   PUSH and MAPF-LNS2 are our own versions for trains.
*   The rule planned 15 maps with 200 trains. Map 8810 could not be prepared, because one train had no route, so 14 were
    used.
*   Two simulator files were edited 23 seconds after the freeze and before the simulator runs. One edit fixed how the version
    without the order search is switched on; the other is a comment. Undoing them gives the frozen hashes again: see the
    [note](frozen-note.md). All other listed source files match.

## Files

`runs-railway.jsonl` (1,104 runs, scores in seconds), `runs-simulator.csv` (348 runs), `summary-railway.txt` and
`summary-simulator.txt` (the analysis output), `frozen.sha256`. The test problems are not published here:
they contain third-party timetable and delay data. Scripts: `research/2026-12-25-sprint-rail/`.
