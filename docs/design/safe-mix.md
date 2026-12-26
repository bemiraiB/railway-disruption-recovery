# Safe-mix recovery

Safe-mix is the route-repair stage of the method now called
[SPRINT-Rail](sprint-rail.md). Code and earlier results keep the old name.

*   **Status:** Built; the final test is described in the
    [pass rule](../results/2026-12-24-safe-mix/pass-rule.md)
*   **Decision record:** [ADR-0011](../adr/0011-safe-mix-recovery.md)

## The idea

A breakdown leaves two plans. In the **safe plan** every train keeps its route and its place in
the queue; nobody clashes, but delay spreads. In the **late timetable** only the late trains are
shifted; most trains are on time, but some clash. Safe-mix takes the late timetable and repairs it
train by train. A train that cannot be placed falls back to its path in the safe plan.

```mermaid
flowchart LR
  A[Breakdown] --> B[Safe plan]
  A --> C[Late timetable,<br/>has clashes]
  C --> D[Take out trains<br/>until nobody clashes]
  D --> E{Anybody<br/>waiting?}
  E -- yes --> F[Place one:<br/>free route, else push,<br/>else its safe path]
  F -- trains in its way wait --> E
  E -- no --> G[Valid plan]
  G --> H[Repeat: this plan is<br/>the next safe plan]
  H --> I[MAPF-LNS in the<br/>time left]
  B -. always the fallback .-> G
```

## Placing one train

1.  **Free route.** The earliest arrival that clashes with nobody on the board.
2.  **Push.** At most `max_pushes` times per train: the route that is cheapest when every clash
    has a price. The trains in its way are taken out and wait. Trains on their safe path cannot
    be pushed.
3.  **Safe path.** The train takes its path in the safe plan and is locked. The trains in its way
    are taken out and wait.

## Why it always ends with a valid plan

*   Two paths of the safe plan never clash, because the safe plan is valid.
*   So a train that takes its safe path never meets another locked train, and a locked train is
    never taken out again. With *N* trains, step 3 happens at most *N* times.
*   Step 2 happens at most `max_pushes` times per train, so at most *N* · `max_pushes` times.
*   Between two such events only step 1 happens, and each time one train fewer is waiting.
*   Hence the board is empty of waiting trains after finitely many steps, and nobody clashes,
    because every step takes out whoever clashes with the train it places.

If the time runs out first, the best valid plan so far is used; at the start that is the safe
plan itself. The adopted plan never has more delay than the safe plan.

## Several first mixes

The order in which trains are placed matters, so there are up to `mixes` first mixes within the
time, and the best plan goes on. The first one uses the late timetable as it is, so that a better
plan is there at once. Before every further one, the collision search of MAPF-LNS2 removes clashes
until `patience` rounds in a row brought nothing; the mix then settles what is left. MAPF-LNS2
alone has no valid plan while one clash is left.

## Repeated safe-mix

The proof needs *a* valid plan, not a special one. So after the first mix the current plan becomes
the safe plan, and a round works like this:

1.  Draw a late train; later trains are drawn more often.
2.  Give it the route that is cheapest when every clash costs a price, drawn anew between
    `lowest_price` and `highest_price` time steps. Only routes that save more than they cost count.
3.  Take out the trains in its way and place them as above.
4.  Keep the result when the summed arrival times did not grow; otherwise undo the round. A round
    stops early once even the best possible arrivals of the waiting trains cannot save it.

## Breakdowns are walls

A broken-down train cannot be moved at any price. The search does not let anybody arrive on its
cell before the repair time. The rival from MAPF-LNS2 gets the same information.

## Parts and code

| Part | Code | Origin |
|---|---|---|
| Safe plan | `delay_propagation` | known: keep routes and order |
| Late timetable | `pricing/timetable_start` | known: keep the running plan |
| Route search with walls and prices | `pricing/interval_search` | safe-interval search with prices |
| Board and guarantee | `recovery/mix_board` | known parts (MD-PIBT), combined for trains |
| First mix | `recovery/safe_mix` | known parts (MD-PIBT), combined for trains |
| Repeated safe-mix | `recovery/mix_improver` | close to PUSH, EPIBT and Compass |
| Rival: PUSH for trains | `recovery/push_repair` | PUSH (arXiv 2608.06702), adapted |
| Clash removal before further mixes | `recovery/collision_search` | MAPF-LNS2 (AAAI 2022), rebuilt |
| Rival: partial replanning | `recovery/partial_replan` | Flatland 2020 winner (ICAPS 2021), rebuilt |

Closest published work, all for robots: MD-PIBT (arXiv 2603.23405) pushes several robots at once and
sends a stuck robot back to its safe path. PUSH (arXiv 2608.06702) and EPIBT (arXiv 2511.09193) push
one robot at a time and keep the old path when stuck. Compass (arXiv 2612.11549) allows clashes for a
while and makes the best valid plan the next reference. See the
[comparison](../results/2026-12-25-push/index.md). Fioravantes et al. (arXiv 2508.03777) bound the
makespan that breakdowns add when robots adapt their plans locally. None of them treats trains, a
timetable, or the total lateness.

## Differences of the rivals from their papers

*   **MAPF-LNS2.** It starts from the late timetable instead of planning from scratch, knows the
    walls, and has no blocked targets because trains leave the map. When it has not finished after
    half of the time, MAPF-LNS works on the safe plan instead. All of this helps the rival.
*   **All rivals** use the interval search inside MAPF-LNS (`fast_lns`), like safe-mix. It finds the
    same earliest arrivals several times faster than A\* over time steps.
*   **Partial replanning.** A train keeps its old path when the new one arrives later. MAPF-LNS
    uses the time that is left.
