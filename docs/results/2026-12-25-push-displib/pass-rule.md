# MAPF-LNS2 and PUSH on public railway cases: pass rule, fixed before the test

*   **Written:** 2026-12-25, before any run on the new delays.
*   **Cases:** the 15 DISPLIB networks of the [earlier recovery test](pass-rule-recovery.md) (nor4_large, nor5_small, nor5_large; 171
    to 505 trains) with **new delay seeds 4, 5 and 6**, so 45 problems. Practice used delay seed 1 only.
*   **Score:** seconds late against the running timetable, all trains; checked by DISPLIB's program.
*   Three solver seeds, one core per run, averaged per problem, then per network.

| Name | Settings |
|---|---|
| `mix` | safe-mix as frozen on 24 December: `method=mix first_mix_share=0.05 mix_share=0.4 order=0` |
| `lns` | MAPF-LNS: `method=lns order=0` |
| `lns2` | MAPF-LNS2, then MAPF-LNS: `method=lns2 lns2_group=16 order=0` (16 was slightly better than 8 and 32 in practice) |
| `push` | PUSH adapted to one repair, then MAPF-LNS: `method=push order=0` (best of 7 settings in practice) |
| `mix_push` | safe-mix with PUSH in place of our repeated step: `mix` plus `repeat=push draw_late=0` |

## The rules

1.  Every plan is valid and no 10 s run takes more than 10.5 s.
2.  At 10 s safe-mix leaves less lateness than **MAPF-LNS2**, with the 95 % interval below zero.
3.  At 10 s safe-mix leaves less lateness than **PUSH**, with the 95 % interval below zero.

Mean log ratio per network, 10,000 bootstrap samples of the 15 networks. Reported only: 1 s; `mix_push`; the lateness above the
unavoidable part. In practice the leads were only 1 to 2 %, so a tie is a likely result and will be reported as one.
Nothing is tuned afterwards.
