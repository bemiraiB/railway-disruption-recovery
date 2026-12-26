# Train-order search: not used

**Verdict.** The search failed point 1 of the [pass rule](pass-rule.md) and stays out of the
final method. The final method is the prices with the clash repair (`arp_trains`).

684 runs, all plans valid, longest 10 s run 10.24 s. Change in delay, 95 % interval, scenarios won:

| Trains | Compared | Change | Interval | Won |
|---|---|---|---|---|
| 400 | with search and without, 10 s | -2.1 % | -5.9 to +1.1 % | 8 of 18 |
| 200 | with search and without, 10 s | +0.4 % | -1.0 to +2.2 % | 10 of 20 |
| 400 | with search and without, 30 s | +1.5 % | -1.5 to +4.9 % | 8 of 18 |
| 200 | with search and without, 30 s | +3.0 % | +1.8 to +4.3 % | 2 of 20 |
| 400 | without search 10 s, MAPF-LNS 30 s (size 4) | -28.9 % | -33.7 to -22.2 % | 17 of 18 |
| 200 | without search 10 s, MAPF-LNS 30 s (size 8) | -24.4 % | -29.8 to -19.0 % | 20 of 20 |

**Fewer scenarios than planned.** Seeds 8500 and 8510 with 400 trains have no scenario: the
generator fails on them (a train without a route; no first timetable). 18 are left.

**Why it does not help (from tuning on old scenarios).** In the same spare time the search beats
MAPF-LNS by about 6 %. But the prices still improve quickly at 10 s, so the 2 s taken from them
cost about as much as the search wins. On the tuning scenarios the gain looked like 1 to 7 %; it
did not hold on new ones.
