Protocol, written 2026-12-26 before the runs below.
- Program: SPRINT-Rail final (train-priority build, no priority file = every train counts the same). Options as in the final test of 25 December, not tuned here.
- One core per run, 10 s (5 random seeds) and 60 s (3 seeds). Main number: the median run. Best and worst are also given.
- Best known score: the lowest of DISPLIB's site list, Staerk et al. ATMOS 2026 (tables 5-7), Fuchs et al. 2026 (appendix B upper bounds, 10 min and 1 h).
- Win: median below the best known score. Tie: equal. Lose: above.
- Every plan is checked with DISPLIB's displib_verify.py v0.3.

Addition, written before the runs of the 30 Siemens (smi) and Swiss (swi) cases.
- These cases need several tracks per step, own release times per use and (swi) scores on the way. A variant of the program (multi/) adds that. Method, steps and settings are the same; the settings were not tuned.
- While it was built, short trial runs were made on these same 30 cases to find errors, so they are not unseen.
- Needed only for swi: a first order that respects tracks held from the start or kept at the exit, new tries when the first plan is not ready, and rerouting a train that pays a fixed route cost although nobody is in its way.
- Same runs: 10 s x 5 seeds, 60 s x 3 seeds, one core. A run without a plan counts as "no plan".
