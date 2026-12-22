# MAPF-ARP for trains

*   **Status:** Built and tested; results in
    [MAPF-ARP on trains](../results/2026-12-23-mapf-arp-trains/index.md)
*   **Source:** Wang, Su, Luo, Gao and Lu, *Adaptive Resource Pricing for Multi-Agent Path
    Finding via Space-Time Resource Competition*, [arXiv 2612.01756](https://arxiv.org/abs/2612.01756),
    AAAI 2027; the authors' program is [MAPF-ARP](https://github.com/YxuanwKeith/MAPF-ARP)
*   **Decision record:** [ADR-0010](../adr/0010-adaptive-resource-pricing.md)

## The idea

MAPF-LNS always holds a plan without clashes and improves it a few trains at a time. MAPF-ARP
works the other way round. Every train first takes its best route, and clashes are allowed. Each
clash then gets a price. Trains that clash are planned again and either pay, wait or go another
way. Prices rise until no two trains want the same track at the same time.

```mermaid
flowchart LR
  A[Disruption] --> B[Safe plan:<br/>delay propagation]
  B --> C[First plan,<br/>clashes allowed]
  C --> D{Clash left?}
  D -- yes --> E[Pick one at random,<br/>raise its price]
  E --> F[Replan the trains in it]
  F --> D
  D -- no --> G[LNS in the<br/>time left]
  D -- time nearly over --> H[Repair the<br/>last clashes]
  H --> G
  G --> I[Valid plan]
  B -. always the fallback .-> I
```

## Every part of the paper, and where it is

| Part of the paper | Code | On trains |
|---|---|---|
| Vertex, edge and target resources, usage sets, base price for a resource in use | `price_table` | vertex and edge; see *Targets* |
| A\* over cells and time steps with prices in the cost | `priced_search` | same |
| Pick one overloaded resource at random, remove its users, raise its price, replan them in random order (Algorithm 1) | `resource_pricing` | same |
| Target prices that jump past a threshold, a cost-to-go table that contains them, a beam search for the owner | `hard_targets`, `priced_search` | see *Targets* |
| Stagnation: scale all prices, replan a random share of the clashing agents | `resource_pricing` | same |
| LNS afterwards (the paper's ARP+LNS) | `LnsSession::run` | same |
| Parameters of Table 1: base price 1, increment 1, 30 stalled rounds, scale 1.4, share 0.3, target threshold 10 | `pricing_types.hpp` | same |

`PricingSettings.paper()` runs exactly these parts. The code was written for this project from
the paper and from reading the authors' program; no source lines were copied.

### Where the authors' program differs from the paper's text

*   **Stagnation.** The paper perturbs after 30 rounds without progress. The program also wants
    the overload to have grown by at least max(10, 20 %) over the best, or waits for 90 rounds,
    and it measures progress from the overload before the perturbation. We follow the program,
    because the paper's rule gave more delay in our check. `StagnationRule.PAPER` selects the text.
*   **Waiting** uses the cell's own link as a second resource, so sharing a wait costs twice.
*   **Beam width** 50 comes from the program's README; the paper does not name it.

### Check against the paper

On `empty-32-32` with 25 random scenarios per row (our own draws, not
the authors' files) and a 30 s limit:

| Agents | Delay, paper | Delay, ours | Seconds, paper | Seconds, ours | Solved, ours |
|---|---|---|---|---|---|
| 300 | 397.7 | 380.4 | 0.4 | 0.30 | 25 of 25 |
| 350 | 699.9 | 706.7 | 0.9 | 0.70 | 25 of 25 |
| 400 | 1180.4 | 1227.4 | 1.6 | 1.51 | 25 of 25 |
| 450 | 1911.4 | 2037.5 | 3.3 | 2.91 | 22 of 25 |
| 500 | 2973.5 | 3128.4 | 6.0 | 4.86 | 21 of 25 |

Mean delay is within 7 % of the paper in every row, over the solved runs. Two limits of this check: the machines
and scenarios differ, and we did not run the authors' program ourselves. Seven of our 50 runs at
450 and 500 agents found no plan in 30 s; the paper reports 5 of 750 over all its maps. We have
not found the cause.

## What trains change

| Robots in the paper | Trains here |
|---|---|
| State is a cell | State is a cell and a heading; the track decides the moves, no turning on the spot |
| All agents stand on the map at time 0 | Trains also wait off the map; that costs time but no price |
| Every agent can move at once | A broken train cannot move before its repair time |
| Agents stay at their targets | Trains leave the map on arrival |

**Targets.** Because a train leaves, its target never stays blocked. Target prices and hard
targets therefore have nothing to act on with trains. They are complete and tested in the
stay-at-target mode for robots.

## Our additions

Each one is off in `PricingSettings.paper()` and can be switched on alone.

1.  **Timetable start** (`timetable_start`). Trains keep the running timetable, late ones shifted,
    so the method only has to solve what the breakdown caused. Pricing starts a second time from
    scratch, as in the paper, when 40 % of the budget is still left; the better plan stays.
2.  **Section prices** (`rail_sections`, `section_prices`). Two trains that meet head-on on single
    track cannot pass. Pricing one cell only moves the meeting to the next cell. So the whole
    section between two switches gets a price, paid once per opposing train met in it. Like the
    paper's target price it has no time index, and past the same threshold it jumps to the time
    a train needs for the section. *In the comparison this gave no measurable gain*, so it is a
    candidate for removal.
3.  **Interval search** (`interval_search`). Between two prices, waiting is free, so all those time
    steps are one node, as in safe-interval path planning (Phillips and Likhachev, 2011). It finds
    a path of exactly the same cost as the paper's search. On an open robot grid it is slower, so
    the paper's search stays the default there.
4.  **Clash repair** (`clash_repair`). With a fixed time limit the prices may not be finished. In
    the last 10 % of the time, trains that still clash are taken out (those off the map first) and
    planned again around the others, with the interval search and clashes forbidden.

A plan is adopted only when it is valid and has less delay than the current one, so the result is
never worse than delay propagation.

## How it is checked

*   Both searches give the same cost on random prices, with and without sections.
*   Prices cancel out after insert and erase; a swap and a shared cell are both overloads.
*   Every variant ends in a plan that `core/plan_check.py` accepts. That check shares no code with
    the planner. Plans also run step by step in Flatland without a deviation.
*   The clock includes the first plan. Graph building is outside it, for every method.

## Limits

*   The method is random and time-limited, so two runs differ.
*   There is no proof of optimality, and no bound on how long pricing takes.
*   Only Flatland maps with generated timetables and one breakdown at a time were tested.
