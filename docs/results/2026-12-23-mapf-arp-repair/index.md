# Faster clash repair, 23 December 2026

!!! warning "Not a recovery result"

    The pass rule held as written, but on 24 December we
    [found](../index.md#the-flaw-found-on-24-december) that most of this gain comes from improving
    a poor starting timetable, not from recovering after the breakdown. Don't quote it as recovery.

**Verdict: pass.** With 400 trains every one of 60 runs now finds a better plan in 10 s; the
first version missed 15 of 60 on the same scenarios. The new method at 10 s leaves 25.6 % less
delay than MAPF-LNS at 30 s (95 % interval 21.8 to 29.7 % less), better in 20 of 20 scenarios.
The [rule](pass-rule.md) was written before the runs; the 40 scenarios had not been used before.

| Rule (400 trains) | Result |
|---|---|
| At most 1 of 60 runs without a better plan | pass, 0 of 60 |
| New method at 10 s against MAPF-LNS at 30 s | pass |
| Every plan valid | pass, 1,080 of 1,080 |
| No run over 10.5 s | pass, longest 10.17 s |

## Delay left

Share of the delay of the safe first plan that is still there (mean over 20 scenarios):

| Method | 200 trains, 5 s | 10 s | 30 s | 400 trains, 5 s | 10 s | 30 s |
|---|---|---|---|---|---|---|
| MAPF-LNS, group size 4 | 72 % | 68 % | 63 % | 92 % | 88 % | 77 % |
| MAPF-LNS, group size 8 | 72 % | 67 % | 59 % | 93 % | 89 % | 78 % |
| **New method**, given that time | **53 %** | **48 %** | **45 %** | **69 %** | **58 %** | **41 %** |
| First version | not run | 48 % | not run | not run | 72 % | not run |

With only 5 s and 400 trains it leaves 11.6 % less delay than MAPF-LNS at 30 s (8.1 to 15.7 %).
This was not a rule set in advance, so it needs its own test before it is claimed.

## What each part adds

Delay of the full method against the method without that part, at 10 s (negative: the part helps):

| Part left out | 200 trains | 400 trains |
|---|---|---|
| Clash repair | -1.8 % (-5.2 to +0.5) | -40.0 % (-43.4 to -36.2) |
| Interval search in the pricing rounds | -6.1 % (-9.7 to -2.9) | -17.4 % (-21.2 to -13.8) |
| Section prices | +6.3 % (+2.4 to +11.9) | -3.1 % (-7.7 to +1.7) |
| Against the first version | +0.7 % (-2.1 to +5.3) | -18.6 % (-23.1 to -14.1) |

*   Without the repair, 50 of 60 runs with 400 trains end without a better plan.
*   Section prices made the result worse with 200 trains in both comparisons and did not
    measurably help with 400. They should be switched off, which needs one more test.

## Limits

*   With 200 trains 1 of 60 runs still found no better plan (seed 8407, solver seed 1), also with
    5 s and 30 s. The repair does not solve that case; the cause is not known.
*   The first version ran in a second batch after the others, on the same machine.
*   The interval search was left out of the pricing rounds only; the repair always uses it.
