# SPRINT-Rail with train priority, 26 December 2026

**Verdict: every rule passed. SPRINT-Rail can now follow India's official priority order.** Against our model of the
published rules, weighted lateness is 28.8 % lower on lines and 25.9 % lower on networks. The price is paid by goods
trains, and older methods that get the same additions do equally well. The [rule](pass-rule.md) was fixed before the
problems were built. 54 problems, 648 runs of 10 s on one core, every plan valid, longest run 10.05 s.

## The method

Each train has a class and each class a weight; the score is late seconds times weight. The order of the classes is official
(South Central Railway Operating Manual 2023, page 61; three other railways print the same order). **The weights 16, 8, 4 and
1 are our choice**, made on 39 practice problems (858 runs). No official numbers were found. Weighted lateness is
a standard measure, not a new one. See [ADR-0015](../../adr/0015-weighted-lateness-for-train-priority.md).

This reopened the method, which had been frozen on 25 December, for a goal set after the
[first comparison with a controller's rules](../2026-12-26-controller-rules/index.md).

## Weighted lateness

| SPRINT-Rail against | 9 lines, 36 problems | 6 networks, 18 problems |
|---|---|---|
| Model of the controller's rules (rule 2) | **-28.8 % (-46.6 to -14.6)** | **-25.9 % (-37.5 to -11.6)** |
| First come, first served (rule 2) | **-48.9 % (-63.0 to -32.8)** | **-50.8 % (-64.9 to -30.6)** |
| Second model: broken-down trains keep their class | -22.3 % (-39.3 to -9.5) | -21.2 % (-31.6 to -9.5) |
| SPRINT-Rail without priority | -8.1 % (-13.7 to -4.0) | -22.5 % (-35.4 to -7.9) |
| MAPF-LNS with the same additions | 0.0 % (-0.1 to 0.2) | +0.2 % (-0.4 to 0.8) |
| MAPF-LNS2 with the same additions | +0.7 % (0.0 to 1.9) | +0.4 % (-0.4 to 1.4) |
| PUSH with the same additions | +0.5 % (-0.2 to 1.7) | **+2.1 % (0.9 to 3.2), PUSH is better** |

Average per line or network with 95 % interval; minus means that SPRINT-Rail is better. "Same additions" are the weights, the
start plan and the train-order search.

## Minutes late per train

| Class | Lines: SPRINT-Rail | no priority | rules | Networks: SPRINT-Rail | no priority | rules |
|---|---|---|---|---|---|---|
| Rajdhani, Shatabdi, Duronto | 19.9 | 22.0 | 28.3 | 49.5 | 58.6 | 49.6 |
| Superfast, mail, express | 37.9 | 41.3 | 45.9 | 49.5 | 63.9 | 58.1 |
| Passenger, MEMU | 53.2 | 61.1 | 64.4 | 90.2 | 87.6 | 106.3 |
| Goods | 52.8 | 41.9 | 74.5 | 142.4 | 70.9 | 222.6 |

*   On networks the top class only ties with the rules (-0.4 %, -4.7 to 1.4).
*   Goods trains wait longer than without priority: 53 instead of 42 minutes on lines, 142 instead of 71 on networks.
*   With all trains counted alike, priority costs 13.7 % more lateness on lines and 21.7 % on networks.

## Correction of 27 December: doing nothing can beat the rules

The model of the rules draws the whole chart again. While the [demo](../2026-12-27-demo/index.md) was built, we saw that this can be worse than
letting every train keep its track and its place in the queue. That comparison was missing here. Against the **better of the two** on each
problem, SPRINT-Rail has **27.1 % less weighted lateness on lines** and still 25.9 % on networks. Doing nothing was the
better of the two on 1 of the 54 problems. We recomputed this from the saved plans before publishing.

## What to keep in mind

*   This is a model of published rules, **not** real controllers and not Indian Railways. It knows all delays in advance.
*   Goods trains, signals and breakdowns are assumed.
*   The score doesn't count changes of station track. In the saved plans, 93 % of the trains on lines and 95 % on networks use at least one other
    station track than planned (20 % and 27 % of all planned station tracks). Many of these changes are probably not needed. The other methods
    do the same; the model of the rules changes more (56 % and 43 %).
*   These numbers replace the 36 % and 39 % of the first comparison, whose model applied the 30-minute limit wrongly.

## Files

`runs.jsonl`, `summary.txt`, `frozen.sha256`, and `problems.sha256` for the 54 problems, which are
[not published](../../explanation/data-and-licences.md). In `frozen.sha256`, `solve` is the Linux program and `../pri/` is
`research/2026-12-26-train-priority/`, which also has the practice runs. The solver is in `solvers/displib/`.
