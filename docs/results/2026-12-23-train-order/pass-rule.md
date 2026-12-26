# Pass rule for the train-order search

Written before any run on the scenarios below.

**Question.** Should the final method end with the train-order search? It gets 2 of the 10
seconds; the prices keep 8. All settings were chosen on scenarios used before (seeds 8300-8319
and 8400-8415 with 400 trains, 8100-8107 and 8408-8415 with 200 trains) and are now fixed.

| Item | Value |
|---|---|
| Test scenarios | seeds 8500-8519 with 400 trains and with 200 trains, not used before |
| Solver seeds | 0, 1, 2; the delay of a scenario is the mean of the three |
| Machine | 4 pinned cores, one run per core, shuffled order |
| Old method | `arp_trains`, 10 s |
| New method | `arp_order`, 10 s |

The search goes into the final method when all three hold:

1.  400 trains: the mean of ln(new delay / old delay) over the scenarios has its whole 95 %
    bootstrap interval below 0;
2.  every plan is valid (`core/plan_check.py`);
3.  no run of the new method takes more than 10.5 s.

Otherwise it stays out. Reported, deciding nothing: 200 trains, MAPF-LNS at 30 s (the better of
group sizes 4 and 8), and both methods at 30 s with 400 trains.
