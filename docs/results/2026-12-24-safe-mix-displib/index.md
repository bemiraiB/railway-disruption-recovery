# Safe-mix on public railway cases, 24 December 2026

**Verdict: pass, with a small gain.** On 30 problems with new delays on 15 public networks, safe-mix leaves 2.7 % less
lateness than MAPF-LNS in the same 10 s (95 % interval 1.4 to 4.0 % less), better on 13 of 15 networks. The
[rule](pass-rule-recovery.md) was fixed before the runs. All 540 plans are valid by DISPLIB's program; the longest run took 9.99 s.

| Safe-mix against MAPF-LNS | All 15 networks | nor4_large (5) | nor5 (10) |
|---|---|---|---|
| 10 s (the rule) | **-2.7 % (-4.0 to -1.4)** | -0.5 % (-1.0 to -0.1) | -3.7 % (-5.3 to -2.2) |
| 1 s (reported only) | -9.4 % (-12.5 to -6.2) | -2.4 % (-3.1 to -1.8) | -12.7 % (-15.4 to -9.5) |
| 10 s, both with the train-order search (reported only) | -1.8 % (-2.8 to -0.9) | -0.5 % (-0.9 to -0.2) | -2.5 % (-3.6 to -1.3) |

Much of the lateness cannot be avoided: a train that leaves late arrives late even on an empty network. Above that part, safe-mix
leaves 12.3 % less at 10 s (7.8 to 16.8) and 30.0 % less at 1 s (24.6 to 35.1).

## What to keep in mind

* The gain is far smaller than in the Flatland test (68 % against MAPF-LNS there).
* The gain comes mostly from the better first plan. In practice runs the repeats added nothing measurable (0.1 %, -0.9 to 1.0).
* The first practice version, which did not start from the late timetable, only tied with MAPF-LNS (+0.3 %).
* The older train-order search helps more here than safe-mix: MAPF-LNS with it is 1.2 % better than safe-mix without it.
  The best method on these cases is both together.
* MAPF-LNS2 was not built for these cases. The delays are ours, so no published score can be compared. The networks were seen before.
