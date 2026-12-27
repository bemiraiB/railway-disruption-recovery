# Why is the 23 December version better on Wabtec? Plan, written 2026-12-26 before the runs

The method is not changed. The same frozen program is run with parts swapped by its existing options.
Differences seen in the code: (1) start of the train-order search: price-based plans or route repair (mix + LNS);
(2) share of time for the train-order search: fixed 70 %, or handover when repair stalls, at least 30 %;
(3) race: the four best priced plans each get a short search, the best goes on; route repair gives only one plan.

| Run | Start | Time split | Race |
|---|---|---|---|
| dec23 | prices | 70 % | 4 plans |
| prices_norace | prices | 70 % | no |
| repair_70 | route repair | 70 % | no (one plan) |
| sprint | route repair | handover | no (one plan) |

prices_norace against repair_70 = effect of the start alone. dec23 against prices_norace = race. repair_70 against sprint = time split.
32 Wabtec cases, 60 s and 10 s, at least 2 seeds, one core. Mean change per case of log(score), bootstrap over cases.
Cost of dec23: the 69 problems of the 25 December final test (Indian lines, networks, public, more spare time), 10 s, 2 seeds, sprint rerun next to it.
