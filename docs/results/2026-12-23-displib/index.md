# DISPLIB test, 23 December 2026

**Verdict: pass, all four points.** 15 public cases (171 to 505 trains), 495 runs, one core per run
(Intel Xeon, 2.3 GHz). The [rule](pass-rule.md) and the settings were frozen before the runs.

| Point | Result |
| --- | --- |
| 1. Every plan valid (DISPLIB's program) | 495 of 495 |
| 2. No 10 s run over 10.5 s | longest 9.96 s |
| 3. Ours at 10 s against MAPF-LNS at 30 s | 3.5 % lower score (95 % interval 1.9 to 5.3), better in 13 of 15 |
| 4. nor5 gap to the best published score, at most 10 % | 7.1 % |

Mean gap to the best published score:

| Method | nor4_large | nor5_small | nor5_large | nor5 |
| --- | --- | --- | --- | --- |
| Ours, 10 s | 2.1 % | 6.2 % | 8.1 % | 7.1 % |
| Ours, 60 s | 1.1 % | 5.2 % | 6.2 % | 5.7 % |
| Ours, one attempt only, 10 s | 5.7 % | 7.0 % | 8.7 % | 7.9 % |
| MAPF-LNS, group 8, 30 s | 10.1 % | 6.7 % | 11.1 % | 8.9 % |

## Limits

*   On nor5 the gain over MAPF-LNS at 30 s is small: 1.6 % (0.7 to 2.5). With one attempt it is not certain
    (0.9 % better, interval from 1.8 % better to 0.1 % worse).
*   The timetable start gave no gain here over starting from scratch.
*   60 s barely helps on nor5, so the method gets stuck about 6 % above the best published scores.
*   Published times (21 to 552 s) come from a 10-core computer with Gurobi; they are not a like-for-like comparison.
*   The test needed new code for DISPLIB's tracks and a new step (repeated attempts), so it tests the same
    method, not the same program as on Flatland.
*   The clock starts after the case is read.

## Correction, same day: one train hides most of the nor5 gap

In every nor5 case one train must hold its only starting track for 37,410 s. It is 42,200 to 47,100 s late in the
published plans and in ours, and makes up 61 to 75 % of the best published score. Without that train (compared
with the plans on the DISPLIB list):

| Method | Mean nor5 gap without that train |
| --- | --- |
| Ours, 10 s | 21.2 % |
| Ours, 60 s | 17.1 % |
| MAPF-LNS, group 8, 30 s | 27.1 % |

Ours at 10 s is then 4.5 % better than MAPF-LNS at 30 s (2.5 to 6.6), better in 9 of 10. Point 4 of the pass rule was
met as written, but it was a weak test. Report both numbers.

## Why it gets stuck (diagnosis only, on the nor5 cases, which are therefore no longer unseen)

| Possible cause | Check | Finding |
| --- | --- | --- |
| Extra second at each hand-over | Published plans replayed with it | 116 to 233 s, about 0.2 to 0.3 %: no |
| Route search misses plans | Each train replanned alone in 3 published plans | never worse: no |
| Wrong routes | Our method given the routes of the published plans | worse in all 10 cases: no |
| LNS groups too small | Groups of 16, 32, 64 for 25 s, one case | at most 0.8 % better: hardly |
| Only strict improvements are kept | Slightly worse plans accepted, 45 s, two cases | at most 0.7 % better: hardly |
| Who goes first at many places at once | Our plans changed towards the published ones, with every train that this forces to change | large gains appear only when 126 to 265 trains change together |

The last row is about reaching these particular published plans; it does not prove that no smaller improving change exists.
