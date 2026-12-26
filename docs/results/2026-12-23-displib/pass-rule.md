# Pass rule for the DISPLIB test

Written on 23 December 2026, before any run on the 15 test cases. The settings are frozen; they were
chosen on nor4_small only (seeds 100, 101). nor1_full was used to check the converter.

*   **Test cases:** nor4_large_1-5, nor5_small_1-5, nor5_large_1-5. Seeds 0, 1, 2.
*   **Our method, 10 s:** timetable start, prices (base 1, increment 1, clash unit 60 s, slot 30 s, 30 stalled
    rounds, scale 1.4, share 0.3), interval search, repair in the last 10 %. Repeated from the timetable or
    from scratch until 70 % of the time, then MAPF-LNS (group 8) on the best plan.
*   **Rival, 30 s:** MAPF-LNS, adaptive rules, first plan by departure order, group size 4, 8 or 16. The size with
    the lowest mean score counts, which favours the rival.
*   **Best published score:** the lower of the DISPLIB list (17 September 2025) and Stärk, Borndörfer and
    Lindner (ATMOS 2026).
*   One run per pinned core. The clock starts after the case is read.

All four must hold:

1.  DISPLIB's checking program accepts every plan.
2.  No run given 10 s takes more than 10.5 s.
3.  Our method at 10 s has a lower score than the rival at 30 s: the 95 % bootstrap interval over the cases of the
    mean ln(ours / rival) lies below 0. Seeds are averaged first.
4.  Over the 10 nor5 cases, our score at 10 s is on average at most 10 % above the best published score.

Reported, deciding nothing: 30 s and 60 s, the rival at 10 s, one attempt only, and the published
method's scratch start with one attempt.
