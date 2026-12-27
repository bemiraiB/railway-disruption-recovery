# Work log

What was done on which day (IST). Numbers refer to the [register of experiments](index.md).

| Day | Work | Tests |
|---|---|---|
| 17 Dec | Repository created | |
| 19 Dec | Project structure, C++ MAPF-LNS replanner, Flatland scenarios, baseline sweep; design of the controller with reviews and decision records; step-wise solver session; controller pipeline | |
| 20 Dec | Trial and cloud runs, full controller run, release `controller-v0.1.0`, documentation site; two checks of whether the controller can pay off | 1, 2, 3 |
| 21 Dec | Engine changed to follow the original MAPF-LNS, comparison with the authors' program | 4 |
| 22 Dec | The paper's Table 4; headroom checks with 200 to 400 trains; **controller stopped**; MAPF-ARP for trains built | 5, 6, 7 |
| 23 Dec | MAPF-ARP on trains, faster clash repair; solver for public railway cases; train-order search | 8, 9, 10, 11 |
| 24 Dec | Order search fails in the simulator; **flaw in the recovery measure found**; safe-mix built and tested | 12, 13, 14 |
| 25 Dec | Safe-mix on public cases; search for closest published work; PUSH as a rival; Indian lines built, **test failed**, cause found; handover to the order search; final test, method frozen | 15 to 20 |
| 26 Dec | Comparison with a model of a controller's rules; everything of 22 to 26 December brought into this repository; train priority built and tested; all 112 DISPLIB cases run; Wabtec diagnosis; first version of the demo | 21 to 24 |
| 27 Dec | Demo redesigned as a guided story and a control room; correction of the comparison with the rules; this work brought into the repository | 25 |

## How the commits were made

The work of 22 December up to the morning of 26 December was done outside this repository and committed here on 26 December; the work after that
was committed on 27 December. Each commit has the day and time
the work was finished as its **author date**; its commit date is the day it was really added. `git log --format='%h %ad %s'` shows the
author dates. GitHub's history page may group commits by the later date.
