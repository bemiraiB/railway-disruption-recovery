# Safe-mix on Indian lines, 25 December 2026

**Verdict: fail.** On 9 lines and 54 problems safe-mix ties with MAPF-LNS and MAPF-LNS2 and is slightly worse than PUSH.
864 runs, every plan valid by our own independent checker (`research/2026-12-25-indian-lines/check.py`; DISPLIB's own program could not be downloaded), longest 9.98 s.

| Safe-mix against (minus = safe-mix better) | 10 s | 1 s | 10 s, above the unavoidable lateness |
|---|---|---|---|
| MAPF-LNS | -0.2 % (-1.1 to 0.5) | +0.1 % (-0.7 to 0.7) | 0.0 % (-2.6 to 2.1) |
| MAPF-LNS2 | 0.0 % (-0.2 to 0.2) | +0.4 % (0.1 to 0.7) | +0.2 % (-0.7 to 1.0) |
| PUSH | **+0.7 % (0.1 to 1.2)** | +1.6 % (0.8 to 2.4) | +4.4 % (1.4 to 7.6) |

Mean lateness per problem at 10 s, train-minutes: PUSH 4,704; MAPF-LNS2 4,741; safe-mix 4,746; MAPF-LNS 4,757. Unavoidable: 3,758.

## Real
Stations and passenger times (github.com/datameet/railways, about 2016); parallel tracks at stations (OpenStreetMap contributors, ODbL,
through Overture Maps 2026-12-16); trains per day (official line capacity statements: Prayagraj, Agra, High Density Network);
entry delays (github.com/govinduaruna/railpulse, 53 trains, from etrain.info; raw data not copied here).

## Assumed
Goods trains (random times, 50 km/h, same delays as passenger trains); passenger/goods split where only the total is published
(MGS-NYN, ALD-CNB, BTE-BKI, AWR-MTJ are published; the other 5 lines are estimated); 7 % spare running time; every station a block post on double lines;
2 km blocks with automatic signals; side tracks usable in both directions; no route conflicts in station throats;
3 trains standing 60 minutes; all delays of the day known at the start. Sources are from different years.

## Limits
One-line networks of 80 to 200 km with 16 to 190 trains; no junctions. The limit for using a line (6 minutes) was set after seeing the fit.
PUSH is our adaptation. Two solver seeds, 9 lines.

## Better data found after this test
Another search ([data sources](../../explanation/indian-railway-data.md)) reports real station plans, signal spacing and block running times for
Titlagarh - Jharsuguda, 1.28 million arrival records for September 2024, and an audit with traffic allowances of 7 % to 38 %. Our 7 % is thus at
the low end. A second test should use these; this result stands only for the assumptions above.
