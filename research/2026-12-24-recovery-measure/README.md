# New idea check, 24 December 2026
Prototype only (throwaway code, no tests). Base: v3-order code zip; changes in `code/prototype.diff`.
- `timetables/`: 400-train maps of seeds 8400-8419, timetable improved for 180 s with our own method (seeds 8400-8411 were used while building, 8412-8419 only for the check).
- `fair1.csv`, `var*.csv`: while building. `hold1.csv`: 8 held-out cases, 2 solver seeds, 5 trains broken for 100 steps. `hold2.csv`: 1 train, 30 steps, 1 seed.
- Methods: `lns8` MAPF-LNS; `final` current method (arp_trains); `anchor5` safe mix + prices + LNS; `earlyfix_lns` safe mix once, then LNS.
- `net` = arrival times minus timetable; `late` = only the late trains. The break starts 100 steps after the saved time.
- `sum.py` prints the comparison. No pass rule was written in advance, so this is a room check, not a result for the paper.
