# SPRINT-Rail with the train-order stage: pass rule, fixed before the test

*   **Written:** 2026-12-25, before any final problem was built or run.
*   **Design tested:** route repair as before (up to 40 % of the time, then LNS). After each window of 5 % of the time: if it removed less than
    0.5 % of the lateness that can still be avoided, the train-order search takes over. It takes over after 70 % of the time in any case.
    One setting for all problems (`handover` in the simulator code, `switch=0.005 order=0.3` in the DISPLIB solver).
*   **Score:** seconds (simulator: steps) late at the end against the running timetable. One core and 10 s per plan.

## New problems
| Group | Problems |
|---|---|
| Indian lines | the 9 lines, delay seeds 51 (day), 52 and 53 (day plus 3 trains standing 60 minutes) |
| Indian networks with junctions | 6 networks, two new samples of trains each, delay seed 54 (3 trains standing 60 minutes) |
| Public cases (DISPLIB) | 15 networks, delay seed 55 |
| More spare time (about 25 %) | 9 lines and 6 networks, delay seed 56 |
| Simulator maps | new maps, 200 trains (seeds 8800-8814) and 400 trains (8900-8914), 5 trains broken for 100 steps |

Two solver seeds (simulator: three). Rivals: MAPF-LNS, MAPF-LNS2, PUSH, each as before and with the **same** handover to the **same** order search,
plus today's SPRINT-Rail without it.

## The rules (as told to Sanjit before the build)
1.  Every plan is valid (independent checker) and no run takes more than 10.5 s.
2.  On the Indian lines it leaves at least 3 % less total lateness than **each** old method without the order search, 95 % interval below zero.
3.  On the simulator maps it is not worse than today's SPRINT-Rail: the 95 % interval of added lateness ends below +2 %, for 200 and for 400 trains.
4.  Reported, not a rule: rivals with the same handover. A tie there means that the gain comes from the train order, not from SPRINT-Rail.

**Stop rule:** if rule 2 or 3 fails, the method is not changed any more, and the paper reports where it helps and where it does not.

**What practice suggests:** a gain of about 2 % in total against PUSH on the lines and 1 to 2 % more lateness in the simulator, so rules 2 and 3 can both fail.
The limits were announced before that was known, and they stay.

Mean log ratio per line, network or map; 10,000 bootstrap samples of those.
