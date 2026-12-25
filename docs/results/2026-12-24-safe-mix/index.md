# Safe-mix after breakdowns, 24 December 2026

**Verdict: pass.** With 400 trains, 5 broken-down trains and 10 s, [safe-mix](../../design/safe-mix.md)
leaves 35.5 % less added lateness than the strongest rival, MAPF-LNS2 for trains (95 % interval
29.0 to 42.4 % less), and is better on 30 of 30 maps. The [rule](pass-rule.md) was written before
the runs, and no earlier test or tuning had used the 60 maps.

| Rule | Result |
|---|---|
| 1. Every plan valid, no 10 s run over 10.5 s | pass: 2,520 of 2,520 valid, longest 10.20 s |
| 2. First safe-mix plan within 1 s | pass: slowest 0.39 s |
| 3. Main rule: at least 20 % less than each rival | pass: 35.5 % less than the best rival |
| 4. Better than MAPF-LNS with 30 s | pass: 61.7 % less (57.0 to 66.2) |
| 5. Never clearly worse in the other three cases | pass |
| Prices stay only if they leave at least 3 % less | they do not: see below |

## Added lateness

Mean over 30 maps, in time steps summed over all trains. *Small* is 1 train broken down for 30 steps,
*big* is 5 trains for 100 steps.

| Method, 10 s | 200, small | 200, big | 400, small | 400, big |
|---|---|---|---|---|
| **Safe-mix** | **270** | 3,837 | **472** | **3,579** |
| Safe-mix with prices | 326 | **3,822** | 494 | 4,051 |
| MAPF-LNS2, then MAPF-LNS | 456 | 4,573 | 702 | 5,967 |
| Partial replanning, then MAPF-LNS | 577 | 4,742 | 2,376 | 10,457 |
| MAPF-LNS | 575 | 4,821 | 2,390 | 10,621 |
| MAPF-LNS with 30 s | 513 | 4,516 | 1,960 | 8,824 |
| Prices method, then MAPF-LNS | 818 | 7,517 | 3,433 | 20,313 |

Safe-mix against each rival, typical change per map (geometric mean, 95 % interval):

| Rival | 200, small | 200, big | 400, small | 400, big |
|---|---|---|---|---|
| MAPF-LNS2 | -40 % (-50 to -29) | -16 % (-19 to -12) | -33 % (-40 to -25) | **-36 % (-42 to -29)** |
| Partial replanning | -57 % (-68 to -42) | -21 % (-25 to -17) | -85 % (-88 to -81) | -67 % (-71 to -63) |
| MAPF-LNS | -58 % (-69 to -47) | -22 % (-27 to -18) | -85 % (-88 to -81) | -68 % (-72 to -64) |
| MAPF-LNS with 30 s | -56 % (-66 to -45) | -17 % (-21 to -13) | -82 % (-86 to -77) | -62 % (-66 to -57) |

## What each part adds

Reported only, 30 maps with 400 trains, 10 s, 1,080 more runs, all valid. *Huge* is 20 trains broken
down for 100 steps. Safe-mix against the same method without that part, and against the rivals:

| Safe-mix against | Big: lateness | Typical change | Huge: lateness | Typical change |
|---|---|---|---|---|
| **Safe-mix itself** | **3,559** | | **10,015** | |
| Without the collision search | 3,886 | -10 % (-13 to -6) | 10,754 | -8 % (-11 to -5) |
| Without the repeats | 4,501 | -21 % (-24 to -18) | 12,260 | -18 % (-20 to -17) |
| One plain mix as first designed | 6,828 | -48 % (-53 to -44) | 14,428 | -32 % (-35 to -29) |
| MAPF-LNS2, then MAPF-LNS | 5,798 | -35 % (-42 to -29) | 13,062 | -23 % (-25 to -20) |
| MAPF-LNS | 10,361 | -68 % (-72 to -63) | 14,222 | -31 % (-34 to -27) |

*   The repeats and the pushing carry most of the gain. Close ideas are published for robots
    ([comparison](../2026-12-25-push/index.md)). Without the borrowed collision search the method still leaves clearly less lateness than MAPF-LNS2.
*   One plain mix would not have passed: it leaves more lateness than MAPF-LNS2.
*   With 20 broken-down trains MAPF-LNS2 did not finish in 28 of 90 runs.

## What to keep in mind

*   **MAPF-LNS2 does not always finish.** In 13 of 90 main-case runs it still had clashes after half of
    the time, and MAPF-LNS went on from the safe plan. Where it finished, safe-mix leaves 27 % less;
    where it did not, 67 % less. Safe-mix always ends with a valid plan.
*   **Prices are left out.** In the main case safe-mix without prices leaves 12.8 % less added
    lateness than with them (8.7 to 16.8). In the other cases the difference is small or favours no prices.
*   **One part is not ours.** Safe-mix uses the collision search of MAPF-LNS2 before its later mixes.
*   **The prices method is weak here** because it does not know that a broken-down train closes its cell.
*   All maps come from one generator, and the timetables were improved with our own method.

## On public railway cases

The same idea in our solver for DISPLIB, the public set of real railway cases: 15 networks (171 to
505 trains), a good plan as the running timetable, and newly drawn late departures. The rule was fixed
before the 540 runs, and DISPLIB's program found every plan valid.

*   With 10 s safe-mix leaves **2.7 % less lateness than MAPF-LNS** (1.4 to 4.0), better on 13 of 15
    networks: a pass, but a small gain. With 1 s it is 9.4 % (6.2 to 12.5), on all 15.
*   Much of this lateness cannot be avoided, because late trains arrive late even on an empty
    network. Above that part it is 12.3 % less with 10 s (7.8 to 16.8).
*   MAPF-LNS2 was tested on these cases [one day later](../2026-12-25-push/index.md). Our older train-order search helps more there than
    safe-mix does, and both together are best.

Data: `runs.csv`, `summary.csv`, `comparisons.csv` and `runs_parts.csv` in this folder.
