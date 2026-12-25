# Safe-mix against PUSH: pass rule, fixed before the test

*   **Written:** 2026-12-25, before any run of PUSH on the test maps
*   **Question:** is safe-mix better than the recursive pushing of PUSH (arXiv 2608.06702)?

## What is run

*   The 30 maps with 400 trains (seeds 8700 to 8729) and the 30 with 200 trains (8600 to 8629) of the
    [safe-mix test](../2026-12-24-safe-mix/pass-rule.md), breakdown *big* (5 trains, 100 steps), 10 s, one core, three
    solver seeds averaged per map. Safe-mix and MAPF-LNS2 have not been changed since that
    test and run again next to PUSH. PUSH has never been run on these maps.
*   PUSH is an **adaptation**, not the authors' program: it is made for robots that keep getting new
    goals. See the design notes in `cpp/include/rail_recovery/recovery/push_repair.hpp`.
*   Settings were chosen on ten practice maps (8400 to 8418, even seeds), always the best one for PUSH.

| Name | What it is |
|---|---|
| `safe_mix` | our method, unchanged |
| `lns2` | MAPF-LNS2 for trains, then MAPF-LNS, unchanged |
| `push` | PUSH from the safe plan for half of the time, then MAPF-LNS; best practice settings |
| `push_paper` | the same with the rules of the paper wherever they carry over (400 trains only) |
| `mix_push` | safe-mix with PUSH in place of our repeated step: same start, same time |

## The rules

1.  Every plan is valid and no run takes more than 10.5 s.
2.  **Main rule.** With 400 trains, safe-mix leaves at least 20 % less added lateness than `push`, and the
    95 % interval is below zero.
3.  **Our own step.** With 400 trains, safe-mix leaves less added lateness than `mix_push`, with the 95 %
    interval below zero. If not, the paper must not claim the repeated step as a gain over PUSH.

Average ratio per map (geometric mean), 10,000 bootstrap samples of the maps. The 200-train results are reported
only. A failed rule is reported as failed, and nothing is tuned afterwards.
