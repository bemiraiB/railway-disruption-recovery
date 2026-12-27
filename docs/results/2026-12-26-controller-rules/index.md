# SPRINT-Rail against a model of a controller's rules, 26 December 2026

!!! warning "Replaced by a newer test"
    The model used here applies the 30-minute limit wrongly: to the total wait on all lines instead of one crossing on a single
    line. Use the numbers of the [test with train priority](../2026-12-26-train-priority/index.md), which corrects this.

**Verdict: less total lateness than both rule models, almost all of it on goods trains. Express trains gain
nothing.** This is a model of published rules, **not** a comparison with real controllers or with Indian
Railways. The [rule](pass-rule.md) was fixed before the 54 problems were built. All 216 plans are valid; the longest
run took 10.02 s.

| SPRINT-Rail against | 9 lines, 36 problems | 6 networks, 18 problems |
|---|---|---|
| Class order with the 30-minute limit | -35.6 % (-55.3 to -17.1) | -38.6 % (-50.5 to -21.8) |
| First come, first served | -31.9 % (-44.3 to -20.0) | -27.8 % (-38.8 to -14.5) |

Change in total lateness, average per line or network, 95 % interval. SPRINT-Rail is better on all 54 problems
against the class order. By total minutes the class order leaves 244,942 on the lines and SPRINT-Rail 182,578
(25 % less); on the networks 414,848 and 269,992 (35 % less).

## Minutes late per train, by class

| Class | Lines: SPRINT-Rail | Lines: class order | Networks: SPRINT-Rail | Networks: class order |
|---|---|---|---|---|
| Rajdhani, Shatabdi, Duronto | 35.2 | 37.3 | 57.4 | 57.1 |
| Superfast, mail, express | 42.1 | 41.3 | 55.8 | 49.0 |
| Passenger, MEMU, DEMU | 45.9 | 35.1 | 75.4 | 77.7 |
| Goods | 41.9 | 74.4 | 71.8 | 203.2 |

SPRINT-Rail treats all trains alike, while a controller protects the top trains. The gain is therefore mostly
goods trains that wait less, and some passenger classes are later than under the class order.

## What to keep in mind

*   The class order and the 30-minute limit come from two public web pages. The official manuals could not be
    opened then; they were read for the newer test.
*   The models know every delay in advance and make no mistakes, which favours them.
*   Goods trains, signals and breakdowns are assumed, as in the earlier Indian tests.
*   No public record of controllers' decisions was found, so no claim about them can be made.

## Files

`summary.txt` (the analysis output), `runs-sprint.jsonl` (the SPRINT-Rail runs). Code of the model and the
analysis: `research/2026-12-26-controller-rules/`.
