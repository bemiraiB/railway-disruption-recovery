# Matching the original MAPF-LNS

Our repair engine is meant to be a faithful MAPF-LNS (Li, Chen, Harabor, Stuckey and
Koenig, *Anytime Multi-Agent Path Finding via Large Neighborhood Search*, IJCAI 2021), so
that every extension is measured against a strong, standard baseline. This page lists every
difference we found between our engine and the authors' reference program, what we changed,
and what stays different on purpose. The [parity results](../results/2026-12-21-mapf-lns-parity/index.md)
show that the two now behave the same.

The MAPF-LNS rules are now the default (`SearchMode.ORIGINAL`, `Neighbourhood.ADAPTIVE`).
The rules used for the earlier results are kept as `SearchMode.LEGACY` (`engine: legacy` in
a sweep config) and still reproduce those results exactly (the golden tests check this).

## What MAPF-LNS does, in short

1. Build a first plan with some MAPF solver.
2. Repeat until time runs out: pick a group of agents with a *neighbourhood rule*, delete
   their paths, plan them again one by one in a random order around everyone else
   (prioritized planning), and keep the new paths only if their total cost is **lower**.
3. Choose between three neighbourhood rules with *adaptive LNS*: a rule that saved more cost
   recently is picked more often.

## Every difference, and what we did

| # | Topic | Original MAPF-LNS | Our engine before | Now (default) |
|---|---|---|---|---|
| 1 | Neighbourhood rules | Agent-based (most delayed agent outside a tabu list, plus the agents its restricted random walks bump into), map-based (agents at a random intersection, widened to nearby intersections), random | Our own "delay-based" rule (a train drawn by delay plus trains on its shortest route, topped up at random) and random | All three original rules, re-implemented. Our delay-based rule stays available |
| 2 | Choosing a rule | Adaptive LNS: all weights start at 1, roulette-wheel choice | One fixed rule | Adaptive LNS over the three original rules |
| 3 | Weight update | Reaction factor r = 0.01. The paper moves the weight towards the cost saved; the reference program uses the saving per replanned agent, and lets the weight decay by 1 % when nothing was saved | Not applicable | As the reference program (saving per agent, 1 % decay), since parity is checked against it |
| 4 | Acceptance | Keep the new paths only if **strictly** cheaper | Keep if **not worse** (sideways moves allowed) | Strictly cheaper |
| 5 | Early stop | Stop replanning a group as soon as its partial cost reaches the old cost | Always replan the whole group | Early stop |
| 6 | Time limit per iteration | A hundredth of the total time limit | None | A hundredth of the budget (one-shot solver) |
| 7 | Replanning order | Random | Random by default (other orders available) | Unchanged |
| 8 | Low-level planner | Space-time A\* (no SIPP in the LNS loop), with ties broken at random among equally good nodes | Space-time A\*, ties broken by creation order | Ties broken at random (this mattered: with fixed tie-breaking each iteration improved less) |
| 9 | Agents at their targets | Classic MAPF: agents stay at their targets forever, and other agents may not pass through them | Flatland trains leave the map at their target | Both: Flatland mode unchanged, plus a *stay-at-target* mode for classic MAPF (used for the parity check), with the same target rules and the same "space-only search after the last agent arrives" shortcut |
| 10 | First solution | The paper picks, per map, the solver with the best success rate (EECBS, PP or PPS); the program's default is EECBS. PP uses a random order and retries until it succeeds | Delay propagation (repair of the previous plan) or PP with a heuristic order, then at most 10 random orders | Delay propagation stays the default for Flatland repair (it is part of our problem). PP now uses random orders until one succeeds or time runs out. EECBS and PPS are not implemented; the parity check uses PP in both programs |
| 11 | Cost | Sum of costs (time each agent reaches its target for good); "sum of delays" = cost minus the sum of shortest distances | Total delay = arrival time minus free-flow arrival time | Same quantity: our delay equals their sum of delays. In stay-at-target mode the costs are identical |
| 12 | Neighbourhood size | 4 in the paper's main tests, tuned per map (2 to 16); program default 5 | Chosen by the policy or controller | Unchanged (it is the controller's job) |
| 13 | Counting iterations | An iteration whose rule finds no group is not counted | Not applicable | Counted, and reported as `skipped` |
| 14 | Stopping | Runs until the time limit | Stops early when the delay is 0 (proven optimal) | Unchanged; it cannot change the result |
| 15 | Random numbers | C `rand()`, seeded with 0 | Per-session Mersenne Twister | Unchanged; runs are compared over several seeds |

Things with no counterpart in MAPF-LNS stay as they are: trains entering the map later,
earliest move times after a breakdown, directed rail tracks with headings, and delay
propagation. On a Flatland map an "intersection" for the map-based rule is a cell joined to
three or more other cells by track.

## Licence

The reference program is under the USC Research License (non-commercial), and this
repository is MIT. Nothing was copied: the rules were re-implemented from the paper and
from the program's observed behaviour. The program is only built locally, outside the
repository, as a reference for the parity check. See `THIRD_PARTY_NOTICES.md`.

## Why the check uses MovingAI maps

The reference program reads only MovingAI grid maps and treats agents the classic way
(they stay at their targets). It cannot read a Flatland railway, where tracks are directed,
trains need headings and trains leave at their targets. So we added a grid mode to our
engine and compared both programs on the paper's own benchmark maps, using exactly the same
instances. The Flatland part of the engine shares all the LNS code (rules, acceptance, adaptive
weights, A\*) and differs only in the map and the target rules.
