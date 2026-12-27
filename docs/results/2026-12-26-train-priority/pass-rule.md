# Train priority in SPRINT-Rail: pass rule, fixed before the test

*   **Written:** 2026-12-26, before any problem below was built. Practice: the 39 Indian problems of the 25 December test (858 runs).
*   **This reopens the method** after the stop rule of 25 December, for a new goal that was set after the comparison with a controller's rules.
*   **Method:** SPRINT-Rail of 25 December with weighted lateness in the score, in the choice of trains to repair and in the train-order search.
    Weights 16, 8, 4, 1 (`config/india.priority`), chosen on practice out of five sets. New: it also tries, at the start, the plan that places trains
    class by class (`chart=1`). 10 s, one core, two solver seeds.
*   **Controller's rules (model, corrected):** trains drawn on the chart by class, then departure, each with the earliest arrival. Broken-down trains give way to all.
    A passenger train that entered at most 15 minutes late and waits more than 30 minutes for one single-line section moves up one class (up to 10 rounds; the chart
    with the least weighted lateness counts). It knows all delays in advance, which favours it.
*   **Second controller model:** the same, but broken-down trains keep their class. In practice it is the stronger one. Reported next to the first.
*   **Problems:** 9 lines, delay seeds 71, 72 (real delays of one day), 73, 74 (also 3 trains standing 60 minutes); 6 networks, new samples net7, net8, net9,
    delay seed 75 (3 trains standing 60 minutes). 54 problems.

## The rules
1.  Every plan is valid (independent checker) and no SPRINT-Rail run takes more than 10.5 s.
2.  Weighted lateness is lower than under the controller's rules and under first come, first served, on lines and on networks: mean log ratio per place, 95 % bootstrap interval below zero.
3.  On lines and on networks, classes 1 and 2 are on average (minutes late per train) no later than under the controller's rules, and the 95 % interval (bootstrap over places) of the
    change ends below +5 %. Class 3 is on average no later.
4.  Goods trains are at least 20 % less late than under the controller's rules, on lines and on networks.
5.  Reported, not a rule: today's version without priority; MAPF-LNS, MAPF-LNS2 and PUSH with the same weights, start and order search; the second controller model;
    superfast trains in class 1 instead of 2; share of passenger trains more than 15 and more than 3 minutes late; weights 1, 1/2, 1/3, 1/4 as the yardstick.

**Stop rule:** one test. If a rule fails, the paper uses the version without priority and reports this result too.

**What practice suggests:** rules 1, 2 and 4 pass clearly. Class 1 on networks is close against the controller's rules (66.4 against 68.0 minutes) and slightly worse than the second model (65.9).
Class 3 has few trains (about 75 on lines), so its result can go either way.
