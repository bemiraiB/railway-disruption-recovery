# Safe-mix: pass rule, fixed before the test

*   **Written:** 2026-12-24, before any run on the test maps
*   **Method:** [safe-mix recovery](../../design/safe-mix.md); settings in `configs/recovery/check.yaml`

## The test

*   30 maps with 200 trains and 30 with 400 trains that no earlier test or tuning used: seeds
    from 8600 and from 8700 upwards, taking the next seed where the generator fails.
*   Each timetable is first improved for 180 s without any breakdown. Then everybody follows it
    for 100 steps, and trains on the map break down: 1 train for 30 steps (*small*) or 5 trains
    for 100 steps (*big*).
*   Every method gets the same breakdown, one core and 10 s; MAPF-LNS also gets 30 s. Three
    solver seeds, averaged per map. Runs are shuffled.
*   Score: added lateness, the time steps by which trains arrive after the timetable. Early
    trains do not cancel late ones. The net value and the split into the broken-down trains and
    the others are reported too.

## Rivals

| Name | What it is |
|---|---|
| `lns` | MAPF-LNS from the safe plan |
| `lns2` | the MAPF-LNS2 rules for trains, then MAPF-LNS; it may use half of the time to remove all clashes, else MAPF-LNS works on the safe plan |
| `partial` | partial replanning as by the Flatland 2020 winner, then MAPF-LNS |
| `arp` | our prices method with clash repair, then MAPF-LNS |

All methods, safe-mix included, use the same fast route search inside MAPF-LNS and know the same
repair times. With the older, slower search the rivals looked much weaker than they are.

## The rules: all five must hold

1.  Every plan is valid, and no 10 s run takes more than 10.5 s.
2.  The first safe-mix plan is there within 1 s in at least 99 % of the runs.
3.  **Main rule.** With 400 trains and the big breakdown, safe-mix leaves at least 20 % less added
    lateness than each rival, and the 95 % interval is below zero.
4.  In the same case it beats MAPF-LNS with 30 s, with the 95 % interval below zero.
5.  In the other three cases it is not worse than any rival by more than 5 % (upper end of the
    95 % interval).

Rules 3 and 4 use the average ratio per map (geometric mean); rule 5 uses the ratio of the summed
lateness, because after a small breakdown a map can end with no lateness at all. Intervals come
from 10,000 bootstrap samples of the maps. Both measures are reported for every case.

**Prices** go into the method only if `priced_mix` leaves at least 3 % less added lateness than
`safe_mix` in the main case, with the 95 % interval below zero.

**Reported only** (`configs/recovery/parts.yaml`, 400 trains): what each part of safe-mix adds, and a
breakdown of 20 trains for 100 steps. These runs decide nothing.

A failed rule is reported as failed. There is no further tuning on these maps.
