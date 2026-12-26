# Pass rule for the faster clash repair

Written on 23 December 2026 (IST), before any run on the scenarios below.

**What changed.** In the [first comparison](../2026-12-23-mapf-arp-trains/index.md) 7 of 60 runs
with 400 trains found no better plan in 10 s: the clash repair ran out of time. It now uses the
interval search with clashes forbidden, and gets 10 % of the time instead of 20 %. Both choices
were made on other scenarios (400 trains, seeds 8210-8225).

| Item | Value |
|---|---|
| Test scenarios | seeds 8400-8419 with 400 trains and with 200 trains, not used before |
| Everything else | as in the [first pass rule](../2026-12-23-mapf-arp-trains/pass-rule.md) |

The change passes when, with 400 trains:

1.  at most 1 of 60 runs ends without a better plan than the safe first plan;
2.  the first pass rule holds again: *new method at 10 s* against *MAPF-LNS at 30 s*, whole 95 %
    interval at or below 0, every plan valid, no run over 10.5 s.

Reported, deciding nothing:

*   the finished first version (tag `mapf-arp-trains-v1`) on the same scenarios, run in a second
    batch on the same machine;
*   the method without the interval search in the pricing rounds (`arp_time_step`), without the
    clash repair (`arp_no_repair`), without section prices (`arp_no_sections`), and with only 5 s.
