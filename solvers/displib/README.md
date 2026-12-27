# Our train method on DISPLIB

Runs adaptive resource pricing (MAPF-ARP, [arXiv 2612.01756](https://arxiv.org/abs/2612.01756)) with our additions for trains,
and MAPF-LNS, on the public [DISPLIB](https://displib.github.io/) train dispatching cases.
Written from scratch; no code of other teams is used. The design is in
[docs/design/displib-solver.md](../../docs/design/displib-solver.md).

The sources are kept exactly as they were frozen for the last test (train priority, 26 December 2026), so they are exempt from the
repository's length, header and format rules
([ADR-0013](../../docs/adr/0013-keep-evidence-as-it-ran.md)). Tests and their pass rules:
[register of experiments](../../docs/results/index.md).

| File | Job |
| --- | --- |
| `scripts/convert.py` | DISPLIB JSON to a small text file; refuses cases the solver does not support |
| `cpp/problem.*` | Reads a case, computes lower bounds |
| `cpp/occupancy.*` | Who holds which track when, clashes, prices |
| `cpp/route_search.*` | Cheapest plan of one train around the others |
| `cpp/pricing.*` | Pricing rounds and the final repair |
| `cpp/lns.*` | MAPF-LNS |
| `cpp/schedule.*` | Score, tightening to the exact hand-over rule, output |
| `scripts/run_test.py`, `scripts/analyse.py` | The frozen test and its evaluation |
| `cpp/mix.*`, `cpp/collisions.*`, `cpp/push.*` | Safe-mix, and the rivals MAPF-LNS2 and PUSH |
| `cpp/order_search.*`, `cpp/handover.hpp` | Train-order search, and when it takes over |
| `cpp/priority.*`, `config/india.priority` | Train priority: classes, weights and their check |
| `tests/test_priority.py` | 5 more tests, for train priority; runs the 12 below too and needs `g++` |
| `tests/test_solver.py` | 12 automatic tests on tiny cases; every plan is checked |
| `tests/plan_checker.py` | Our own plan check, used when DISPLIB's program is not at hand |

```bash
g++ -std=c++20 -O3 -march=native -o solve cpp/*.cpp
python -I scripts/convert.py data CASES/nor*.json
./solve data/nor5_large_4.txt plan.json method=arp seconds=10 seed=0
DISPLIB_CHECKER=tests/plan_checker.py python -I tests/test_priority.py  # all 17 tests
```

`DISPLIB_CHECKER` can also point to DISPLIB's own `displib_verify.py`, downloaded from
[displib.github.io](https://displib.github.io/). The solver also builds with Visual Studio
(`cl /std:c++20 /O2 /EHsc /DNOMINMAX /D_USE_MATH_DEFINES /Fesolve.exe cpp\*.cpp`).

## Design decisions

*   **Hand-over.** The search hands a track over one second after it was left. This excludes trains that swap places
    in the same second, also over steps of zero seconds. `tighten()` then keeps the order of trains on each
    track and removes the extra second with the exact DISPLIB rule.
*   **Price of a clash.** Each shared second costs (base + price). A round raises the price over the whole overlap,
    by at least 60 s for the clash, so short overlaps do not need many rounds.
*   **Repeated attempts.** One attempt often takes much less than 10 s here, so the method starts again and keeps the best plan.
    This is new compared with the Flatland version, where 10 s allow one or two attempts.
*   **Supported cases.** One track per step, release time 0, score in seconds late at the end: nor1, nor4, nor5.
