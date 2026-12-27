# SPRINT-Rail on all 112 DISPLIB cases, 26 December 2026

**Result at 60 s: 3 wins, 55 ties and 54 losses against the best known scores**, with an average gap of 4.5 %. At 10 s it is 0 wins,
45 ties, 67 losses and 8.7 %. 896 runs on one core; DISPLIB's own checker (version 0.3) accepted every plan. This is a
measurement with a [protocol](pass-rule.md) written before the runs, not a test with a pass rule.

A win means that the typical (median) run is below the best known score, a tie that it is equal. 72 of the 112
best scores are proven to be the best possible, so a tie is the most anyone can reach there. All 55 ties at 60 s are among these 72.

| Group | Cases | Win / tie / lose, 10 s | Win / tie / lose, 60 s | Average gap, 60 s |
|---|---|---|---|---|
| Siemens, no gap between trains (`smi_close`) | 9 | 0 / 7 / 2 | 0 / 7 / 2 | 0.8 % |
| Siemens, with gap (`smi_headway`) | 12 | 0 / 9 / 3 | 0 / 8 / 4 | 0.4 % |
| Swiss Railways (`swi`) | 9 | 0 / 7 / 2 | 0 / 9 / 0 | best score is 0 |
| Norway 1 to 3 (`nor1` to `nor3`) | 30 | 0 / 20 / 10 | 0 / 26 / 4 | 0 to 4.7 % |
| Norway 4 (`nor4`) | 10 | 0 / 2 / 8 | 0 / 5 / 5 | 0 and 3.3 % |
| Norway 5, Oslo (`nor5`) | 10 | 0 / 0 / 10 | 0 / 0 / 10 | 1.7 and 5.1 % |
| Wabtec, 16 hours (`wab_small`) | 16 | 0 / 0 / 16 | 0 / 0 / 16 | 15.6 % |
| Wabtec, 24 hours (`wab_large`) | 16 | 0 / 0 / 16 | 3 / 0 / 13 | 7.9 % |

The three wins are `wab_large_2`, `wab_large_6` and `wab_large_11`. `table.csv` has every case.

## The version of 23 December is better on Wabtec

The [solver of 23 December](../2026-12-23-displib-order/index.md) is the same program with other options (`method=arp`). In one run of 60 s per case it
was below the best known score on 13 of the 32 Wabtec cases. New best scores belong to that version, **not** to SPRINT-Rail. The
reason was looked for [the same day](../2026-12-26-wabtec-diagnosis/index.md).

## What to keep in mind

*   **None of the cases is unseen.** Norway and Wabtec were used in earlier tests, Siemens and Swiss while their support was
    built. The settings were not tuned here.
*   The others used more hardware: up to 8 threads and 10 minutes in the contest, 10 cores (Stärk et al., ATMOS 2026), 8 cores and up to an
    hour (Fuchs et al., 2026). But Stärk et al. solve 58 of the 72 proven cases in under 10 s, so they are also fast there.
*   The Siemens and Swiss cases ran on a [variant of the solver](../../design/displib-solver.md#variant-for-several-tracks-per-step).
*   Two runs of 10 s on `swi_9` took 10.5 and 10.8 s.
*   In Norway 5 one parked train causes most of the score in every plan, which makes the gap look smaller than it is.
*   Best known scores were collected on 26 December 2026; newer ones may exist.

## Sources of the best known scores

[DISPLIB](https://displib.github.io/), [Stärk et al., ATMOS 2026](https://drops.dagstuhl.de/storage/01oasics/oasics-vol147-atmos2026/OASIcs.ATMOS.2026.6/OASIcs.ATMOS.2026.6.pdf),
[Fuchs et al., ETH Zurich 2026](https://www.research-collection.ethz.ch/server/api/core/bitstreams/ac120b34-4220-4888-833a-43a603bacb2d/content).
`best-known.json` names the source of each score.

## Files

`runs-nor-wab.jsonl`, `runs-smi-swi.jsonl`, `runs-23-dec-version-wab.jsonl`, `table.csv`, `best-known.json`, `frozen.sha256`. Code:
`research/2026-12-26-displib-benchmark/`. In `frozen.sha256`, `solver/` is `solvers/displib/`. The protocol got its second part before the Siemens and Swiss runs,
so the list has two hashes for it.
