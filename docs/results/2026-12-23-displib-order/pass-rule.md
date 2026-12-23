# Pass rule for the train-order test

Written on 23 December 2026, before any run on the test cases. Settings are the defaults in
`cpp/order_search.hpp` and `cpp/main.cpp`. They were chosen on nor5_small_1, nor5_small_3, nor5_large_2,
nor5_large_4, wab_small_1, wab_small_12, wab_large_1 and wab_large_9 (seeds 100-102 and 200-203).

**Main test cases, not used before (38)**

*   wab: the other 28 wab cases (30-48 trains, a different railway, many routes, tracks closed 360 or 396 s after a train).
*   fresh: 10 cases made from the public nor5 timetables with newly drawn late trains (`scripts/make_delays.py`, seed
    20261223). They have no published score.

**Also run, deciding nothing**

*   small: nor1_critical_0-9, nor1_full_2-4, nor2_1-5, nor3_1-5 (not used before, but easy).
*   seen: nor4_large_1-5 and nor5 (used in the last test and its diagnosis; four of them for the settings).

**Methods,** seeds 0, 1, 2, one run per core: new method at 10 s and 60 s; old method (prices, then MAPF-LNS, no
order search) at 10 s; MAPF-LNS (group 8) at 30 s; order search without prices at 10 s.

All must hold:

1.  DISPLIB's checking program accepts every plan, and every run gives a plan.
2.  No run given 10 s takes more than 10.5 s.
3.  New at 10 s has a lower score than old at 10 s, on wab and on fresh separately: the 95 % bootstrap interval over the
    cases of the mean ln(new / old) lies below 0. Seeds are averaged first.
4.  New at 10 s has a lower score than MAPF-LNS at 30 s, judged in the same way.
5.  On the 28 wab cases, new at 10 s is on average at most 10 % above the best published score (the lower of
    the DISPLIB list and Staerk, Borndoerfer and Lindner, ATMOS 2026). The 10 % is our own choice.

If "order search without prices" is as good as the new method, the prices are not needed, and we say so.
