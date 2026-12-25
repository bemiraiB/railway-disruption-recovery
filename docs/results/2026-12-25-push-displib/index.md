# MAPF-LNS2 and PUSH on public railway cases, 25 December 2026

**Verdict: pass on all three rules, with a lead of about 1 %.** 45 problems with new delays on 15 public networks,
1,215 runs, every plan valid by DISPLIB's program, longest 10 s run 9.96 s. The [rule](pass-rule-rivals.md) was fixed before.

| Safe-mix against | 10 s, 15 networks | nor4_large (5) | nor5 (10) | 1 s, 15 networks |
|---|---|---|---|---|
| MAPF-LNS2 (rule 2) | **-0.9 % (-1.4 to -0.5)** | -0.7 % | -1.0 % | -4.1 % (-5.7 to -2.7) |
| PUSH (rule 3) | **-1.3 % (-1.9 to -0.7)** | -1.0 % | -1.5 % | -0.1 % (-1.2 to 1.0), a tie |
| MAPF-LNS | -3.2 % (-4.2 to -2.2) | -1.4 % | -4.1 % | -9.0 % (-12.0 to -6.1) |
| Safe-mix with the PUSH step | +0.7 % (0.2 to 1.3) | -0.2 % | +1.2 % | not run |

* With the PUSH step in place of our repeated step the method is slightly better here. Our repeated step is no gain on these cases.
* MAPF-LNS2 removed all clashes in every run, within 0.12 s. Here a train can always wait outside the network.
* PUSH is our adaptation to one repair. The networks were seen before, and the delays are ours.
