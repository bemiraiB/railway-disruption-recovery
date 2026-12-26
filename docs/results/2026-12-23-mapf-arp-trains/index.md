# MAPF-ARP on trains, 23 December 2026

!!! warning "Not a recovery result"

    The pass rule held as written, but on 24 December we
    [found](../index.md#the-flaw-found-on-24-december) that most of this gain comes from improving
    a poor starting timetable, not from recovering after the breakdown. Don't quote it as recovery.

**Verdict: pass.** With 400 trains the new method leaves less delay after **10 seconds** than
MAPF-LNS after **30 seconds**: 19.5 % less (95 % interval 13.0 to 25.5 % less), better in 16 of
20 scenarios. The [rule](pass-rule.md) was written before the runs.

960 runs: 40 new scenarios, 8 methods, 3 solver seeds, one run per core on a 4-core cloud
machine (Intel Xeon, 2.1 GHz).

| Rule | Result |
|---|---|
| 1. 400 trains: new method at 10 s against the rival at 30 s | pass |
| 3. Every plan valid (independent check) | pass, 960 of 960 |
| 4. No run of the new method over 10.5 s | pass, longest 10.26 s |

## Delay left

Share of the delay of the safe first plan that is still there (mean over scenarios):

| Method | 200 trains, 10 s | 200 trains, 30 s | 400 trains, 10 s | 400 trains, 30 s |
|---|---|---|---|---|
| MAPF-LNS, group size 4 | 70 % | 63 % | 86 % | 75 % |
| MAPF-LNS, group size 8 | 70 % | 61 % | 88 % | 75 % |
| **New method** (`arp_trains`) | **45 %** | **42 %** | **62 %** | **42 %** |
| Published method, then LNS (`arp_paper`) | 75 % | not run | 100 % | not run |

## New method against the better MAPF-LNS group size

| Trains | New method | MAPF-LNS | Change in delay | 95 % interval | Better in |
|---|---|---|---|---|---|
| 400 | 10 s | 30 s | -19.5 % | -25.5 to -13.0 % | 16 of 20 |
| 400 | 10 s | 10 s | -30.0 % | -35.8 to -23.5 % | 18 of 20 |
| 400 | 30 s | 30 s | -44.5 % | -47.9 to -40.9 % | 20 of 20 |
| 200 | 10 s | 30 s | -27.3 % | -32.8 to -21.6 % | 20 of 20 |
| 200 | 10 s | 10 s | -36.0 % | -41.5 to -30.2 % | 20 of 20 |

## Where the gain comes from

Delay of the full method against the method without one part, at 10 s (negative: the part helps):

| Part left out | 200 trains | 400 trains |
|---|---|---|
| Prices (`repair_only`) | -33.4 % (-38.0 to -28.5) | -14.8 % (-20.4 to -8.7) |
| Timetable start (`arp_scratch`) | -3.6 % (-9.3 to +1.1) | -11.0 % (-19.1 to -2.0) |
| Section prices (`arp_no_sections`) | +2.8 % (+0.2 to +5.4) | -1.7 % (-7.2 to +3.8) |

*   The prices of MAPF-ARP carry most of the gain.
*   The timetable start helps with 400 trains.
*   **Section prices do not help.** Our idea of pricing a whole single-track section gave no
    measurable gain with 400 trains and slightly more delay with 200.
*   The published method alone does not finish in 10 s with 400 trains (0 of 60 runs) and
    finishes 26 of 60 runs with 200. Interval search and clash repair, which `arp_paper` lacks,
    were not left out one at a time, so their separate shares are not known.

## Limits

*   In 7 of 60 runs with 400 trains (4 scenarios) the method had no better plan after 10 s and
    kept the safe first plan. MAPF-LNS was better there.
*   Below about 5 s it gives nothing with 400 trains. MAPF-LNS improves from the first second.
*   With 400 trains, 47 of 60 runs ended with a clash repair, so 10 s is still tight.
*   One machine, generated Flatland maps, one breakdown per scenario.

## Files

`runs.csv` (every run), `summary.csv`, `comparisons.csv`. To repeat:

```bash
python scripts/run_pricing_check.py prepare --output results/pricing \
    --scenarios configs/scenarios/large_400_polished.yaml --seeds 8300 8319 --cpus 0 1 2 3
python scripts/run_pricing_check.py prepare --output results/pricing \
    --scenarios configs/scenarios/large_200_polished.yaml --seeds 8100 8119 --cpus 0 1 2 3
python scripts/run_pricing_check.py run --output results/pricing --cpus 0 1 2 3
python scripts/run_pricing_check.py analyse --output results/pricing
```

The timetables are improved for a fixed time before the breakdown, so another machine gets
slightly different scenarios.
