# Train-order search: design and result (23 December 2026)

## What it is

After the priced plan is made, the new search changes who goes first. The timetable is kept as an alternative
graph (Mascis and Pacciarelli 2002), so one change gives exact new times for every train. It looks at what holds a
late train up and then does one of these:

1.  **Turn an order.** One train is moved past another. All other orders that this forces are found first (job-insertion
    closure: Groeflin and Klinkert 2007, Buergy 2017), so there is no deadlock.
2.  **Reroute** one train through the gaps. It may push other trains back.
3.  **Take out 2-3 trains** and put them back, the waiting one first.
4.  **Big change, then repair.** A costly turn is followed by up to 100 small moves and is judged only after that.

Simulated annealing decides what is kept. The search starts from up to 4 priced plans and continues with the best.
Related train methods: Corman et al. 2010 (tabu search with rerouting). None of these parts is new by itself.

## Result: all 5 pre-set rules hold ([pass rule](pass-rule.md))

798 runs, one core each, all accepted by DISPLIB's checker. Longest 10 s run: 9.99 s. 38 main cases not used before.

| New method at 10 s, change in score against | 28 wab cases | 10 fresh Norwegian cases |
|---|---|---|
| Old method, 10 s | -24.9 % (-26.3 to -23.5), 28 of 28 | -1.6 % (-2.0 to -1.1), 10 of 10 |
| MAPF-LNS, 30 s | -44.4 % (-48.6 to -39.8), 28 of 28 | -2.7 % (-3.3 to -2.2), 10 of 10 |
| Order search without prices, 10 s | -7.1 % (-9.8 to -4.7), 24 of 28 | -4.6 % (-6.4 to -2.8), 10 of 10 |

| Mean gap to the best published score | New 10 s | New 60 s | Old 10 s |
|---|---|---|---|
| wab, best as defined in the pass rule | 6.8 % | -2.0 % | 42.4 % |
| wab, stricter: also the ETH paper's 10 min and 1 h values | 9.1 % | 0.1 % | 45.5 % |
| - wab_large (14), stricter | 3.1 % | -5.8 % | 33.9 % |
| - wab_small (14), stricter | 15.0 % | 6.1 % | 57.0 % |
| nor5 (seen before; four of the ten used for the settings) | 3.9 % | 2.5 % | 7.1 % |
| nor5 without the parked train (against the DISPLIB-list plans) | 11.3 % | 6.8 % | 21.2 % |

With 60 s, the best of 3 runs is below every published score we found on 15 of the 28 wab cases (the best plan of any run is in `plans/`; three of them come from 10 s runs, one of these from the search without prices);
the average of the 3 runs is below on 12.

## Limits

*   The ETH values were found after the test. The rule used the DISPLIB list and Staerk et al.; the stricter line adds ETH.
    Published wab values were read from the papers' tables by a web reader; check them by eye before printing them.
*   Published runs used other computers and up to 1 h (ETH, 8 cores) or 4-9 min (Staerk et al.). We used one core.
*   Newer scores may exist that we did not find. The DISPLIB list is from 17 September 2025.
*   No wab case is proven optimal. The proven lower bounds are far below all known plans.
*   The gain on Norwegian cases is small at 10 s. The fresh cases are made by us and have no published score.
*   MAPF-LNS starts from a poor first plan on wab, so its number there is weak evidence.
*   Settings were tuned on 8 cases, 4 of them wab.
*   smi and swi cases are not supported (several tracks per step).

## Bugs found on the way

*   Two clashes could get the same key, so one could be missed. Fixed. All 495 plans of the first test had been accepted by the checker.
*   Trains that stand on a track at second 0 were not checked there. This matters for wab only. Fixed.
