# Train-order search

**Goal.** Improve the plan left by the [prices](mapf-arp-trains.md) by changing which train goes
first in a cell, in the last part of the time budget.

**Model.** An alternative graph (Mascis and Pacciarelli, 2002). Every train is a chain of nodes,
one per state of its route plus one for leaving the map. A train may enter a cell in the step in
which the train before it leaves. The time of a node is the longest path to it, so one changed
order gives exact new times for all trains. A circle in the graph is a deadlock. A swap of two
trains is also a circle.

**Moves.** Each starts from a wait on the critical path of a late train.

| Move | Share | What it does |
|---|---|---|
| order | 5 % | moves one train past the other, with all orders this forces (job-insertion closure; Groeflin and Klinkert, 2007; Buergy, 2017) |
| reroute | 60 % | takes one train out and plans it again through the gaps; it may push others back |
| group | 35 % | does the same with two or three trains, the waiting one first |

Simulated annealing decides what is kept; the best plan is remembered. A kick (an expensive order
move, repaired by further moves) exists but is off: it did not help here.

**Rings.** Three or more trains may move round a ring of cells in one step. The graph cannot
express this, so the trains of a ring are planned again first, one step behind the train ahead.
When that fails, the plan stays as it is.

**Files.** `cpp/{include/rail_recovery,src}/ordering/`: `order_graph` (routes, orders, times),
`order_ranks` (topological order; Pearce and Kelly, 2006), `order_closure` (forced orders),
`order_graph_store` (undo, best plan, self-check), `gap_search` (routes), `order_search` (moves),
`session_ordering` (link to `LnsSession`). Settings: `core/ordering.py`.

**Checks.** With `self_check` every kept move is compared with a full recalculation
(`tests/adapters/test_ordering.py`). `ReservationTable` rejects a clashing plan on adoption.

**What is not new.** The parts are published; Corman et al. (2010) use a related tabu search for
trains. Ours is the combination with prices on clashes.
