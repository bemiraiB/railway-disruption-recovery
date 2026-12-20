# Baseline test bench

This note explains how the bench turns a Flatland 3 breakdown into a replanning problem, how the replanner works, and what the sweep measures.

## 1. Scenarios

A scenario is generated from a scenario config (`configs/scenarios/*.yaml`) and a seed. The same config and seed always give the same scenario.

1. **Network and timetable.** Flatland's sparse rail generator builds the network, and its line generator gives every train a start, a target and an earliest departure. All trains run at speed 1, so one time step moves a train one cell.
2. **Initial plan.** The replanner plans all trains with prioritized planning and then runs a fixed number of LNS iterations (`initial_plan.max_iterations`). An iteration limit, rather than a time limit, keeps the plan independent of machine speed.
3. **Execution.** Flatland runs the plan step by step. Flatland's own malfunction process makes trains break down at random (`malfunctions`).
4. **Disruption.** The first breakdown of a train that is on the map, at or after `disruption.earliest_step`, is the disruption. Earlier breakdowns, and breakdowns of trains still waiting to depart, are absorbed by delay propagation (see below) and the run continues.

The scenario is the state at that moment: where every train is, which way it faces, when it can move next (broken trains must wait out the breakdown), and the plan it was following.

### Matching Flatland's rules

`rail_recovery.env.plan_execution` turns a plan into Flatland actions and checks after every step that each train is where the plan says. The planner follows Flatland 3.0.15's rules exactly:

| Rule | Consequence for the planner |
|---|---|
| A train can stop anywhere on the map. | Waiting is allowed in every cell. |
| Two trains may not share a cell or swap cells in one step. | Vertex and swap conflicts are forbidden. |
| A train may enter a cell another train leaves in the same step, and trains may rotate around a loop together. | Following and rotations are allowed. |
| A train leaves the map in the step it reaches its target. | After arrival a train blocks nothing. |
| A train enters the map one step after it becomes ready to depart. | Earliest entry is computed from its Flatland state. |
| If a broken train's malfunction counter reads `c` at time `t`, it can move at `t + c + 1`. | Each train has an earliest move time. |

When a new plan is issued, pending movement commands that Flatland saved for blocked trains are cleared, as a dispatcher would cancel old orders. The tests run repaired plans in Flatland (with further breakdowns switched off) and check that every train follows its plan to the step.

## 2. The replanner

The replanner lives in `cpp/` and is called through `rail_recovery.solver.solve`.

**State space.** A train's state is its cell and heading. Flatland's transition map gives, for every cell and heading, the headings a train may leave with.

**Single-train search.** Space-time A* finds the earliest arrival of one train while avoiding the reserved trajectories of all other trains. The heuristic is the exact distance to the target on the empty network, from a backward breadth-first search.

**Delay propagation (initial repair).** After a breakdown, each train keeps its route and the order in which trains pass through each cell is kept too (the minimum communication policy of Ma, Kumar and Koenig, AAAI 2017, also used by the 2020 Flatland Challenge winners). A train moves on only when it is the next visitor of its next cell and that cell is free or being vacated. This always gives a conflict-free, deadlock-free plan in microseconds; it only adds delay. It is the "budget zero" answer.

**Large neighbourhood search.** Each iteration:

1. picks a *repair group* of `group_size` trains, either uniformly at random (`random`) or as a delayed train plus trains whose plans use cells on its shortest route (`delay_based`);
2. removes their plans and replans them one by one, in the *replanning order* (`random`, `most_delayed_first`, `shortest_route_first` or `agent_id`), each against all other trains;
3. keeps the new plans if the total delay did not get worse, otherwise restores the old ones.

It stops at the time budget, at an iteration limit, or when no train is delayed (which proves the plan optimal).

**Total delay.** For every train still running, its planned arrival minus its *free-flow* arrival: the earliest it could arrive if it were alone on the network, given its own breakdown and earliest departure. Total delay is the sum. It is never negative, and zero is optimal. Delay is counted in train-steps.

**Anytime curve.** The solver logs the total delay of the initial repair and of every improvement, with the time since the call started. Random choices use a portable random number generator, so a seed gives the same run on every platform (up to where the time limit cuts it).

## 3. The sweep

`scripts/run_baseline_sweep.py` reads a sweep config (`configs/sweeps/*.yaml`). For every scenario and every group size it runs the fixed policy once with the largest budget and reads the result for each smaller budget off the anytime curve. This is exact for the fixed policy, because its choices do not depend on the budget: stopping a run at time `b` gives the incumbent the curve shows at `b`. A budget-aware controller will need one run per budget instead.

Scenario `i` uses seed `base_seed + i`. If that seed has no qualifying breakdown, the next attempt uses `base_seed + i + 100000`, and so on, up to `max_seed_attempts`.

Timing is wall-clock time inside the C++ solver. Parallel workers share the machine, so keep `--workers` at or below the number of physical cores.

## 4. Known limits

- Only speed-1 trains (Flatland's default) are supported.
- Each scenario has one disruption. Online operation, where every later breakdown triggers another repair, is not part of this bench.
- Flatland ends an episode at its own step limit; plans may extend beyond it. Delay is measured on the plan, not on Flatland's episode reward.
