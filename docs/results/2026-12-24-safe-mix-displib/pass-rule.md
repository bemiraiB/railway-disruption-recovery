# Safe-mix on public railway cases: pass rule, fixed before the test

*   **Written:** 2026-12-24, before any run on the test delays.
*   **Cases:** the 15 DISPLIB cases nor4_large, nor5_small and nor5_large (1 to 5 each, 171 to 505 trains). For each, the best
    of our three earlier 60 s plans is the running timetable. New delays: every tenth train on average leaves 5 to 60 minutes
    late. Delay seeds 2 and 3, so 30 problems. Practice used seed 1 only. The networks themselves were seen in earlier work.
*   **Score:** seconds late against the running timetable at the exit, summed over all trains; checked by DISPLIB's program.
*   **Methods:** safe-mix (`method=mix order=0 first_mix_share=0.05 mix_share=0.4`) and MAPF-LNS (`method=lns order=0`), both from the
    same safe plan with the same route search, one core, three solver seeds, averaged per problem.

## The rules

1.  Every plan is valid and no 10 s run takes more than 10.5 s.
2.  At 10 s, safe-mix leaves less lateness than MAPF-LNS, with the 95 % interval below zero (mean log ratio per
    network, 10,000 bootstrap samples of the 15 networks).

Reported only: the same with 1 s; the lateness above the unavoidable part (each delayed train alone on the network); both methods with the
train-order search in 60 % of the time. MAPF-LNS2 has not been built for these cases and is not compared.
The result is reported whichever way it goes, and nothing is tuned afterwards.
