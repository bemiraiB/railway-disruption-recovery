# How recovery is measured, 24 December 2026

**Finding: the earlier gains on trains came mostly from the timetable, not from recovery.** This was a check while
building, without a pass rule.

The tests of 22 and 23 December counted all delay, including delay that was in the timetable before anything broke
down. A method could win by improving a poor timetable. So here the timetable was first improved for 180 s, and only the
lateness that a breakdown adds was counted.

| 400 trains, 5 trains stopped for 100 steps, 8 maps | Net added lateness at 10 s |
|---|---|
| MAPF-LNS | 20,385 |
| Prices with clash repair, the winner of 23 December | 20,312 |
| Prototype that keeps safe paths as a fallback | 10,202 |
| The same without prices | **9,977** |

Under the fair measure the winner of 23 December only ties with MAPF-LNS. The prototype without prices became
[safe-mix](../../design/safe-mix.md), and every later test uses the fair measure.

The maps with one stopped train show the same order: 3,868 for MAPF-LNS, 2,681, 1,574 and 1,312.
Data and prototype code: `research/2026-12-24-recovery-measure/`.
