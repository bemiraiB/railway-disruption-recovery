# Safe-mix on Indian lines: pass rule, fixed before the test

*   **Written:** 2026-12-25, before any run on the test problems. Practice used seed 1 only (one solver seed); there the methods were about equal,
    so a tie is a likely result and will be reported as one. Nothing about safe-mix was tuned on these lines.
*   **Lines:** the 9 of 15 built lines where passenger trains alone run on average at most 6 minutes late against the public timetable.
    This limit was chosen after seeing those numbers, before any method was compared.
*   **Problems:** seeds 2, 3 and 4, each as `day` (real entry delays of one date) and `breakdown` (the same plus 3 trains standing 60 minutes): 54 problems.
*   **Running timetable:** one 30 s plan of MAPF-LNS plus train-order search per line (not safe-mix).
*   **Score:** seconds late at the end of the line against the running timetable, all trains.
*   **Methods and settings:** as frozen on 24 and 25 December (`mix`, `lns`, `lns2`, `push`), one core, two solver seeds.

## The rules
1.  Every plan is valid (own independent checker) and no 10 s run takes more than 10.5 s.
2.  At 10 s safe-mix leaves less lateness than **each** of MAPF-LNS, MAPF-LNS2 and PUSH, with the 95 % interval below zero.

Mean log ratio per line, 10,000 bootstrap samples of the 9 lines. Reported only: 1 s, the two kinds apart, lateness above the unavoidable part.
Nothing is tuned afterwards.
