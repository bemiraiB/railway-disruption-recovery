# Re-analysis of the controller's data, 20 December 2026

**Verdict: no reliable gain found from choosing the group size during the search.** This is an analysis of the
data of the [full run](../2026-12-20-full-run/index.md), not a new test, and it had no pass rule.
The numbers were computed again on 26 December from the saved run data with the scripts in
`research/2026-12-20-controller-reanalysis/`.

## Is the headroom real?

The full run reported about 4 % headroom: the best setting per scenario, chosen afterwards. The table compares that
with plain luck, the best of three runs that all use group size 16.

| Budget | Spread between seeds (median) | Best of all sizes, chosen afterwards | Best of three runs of size 16 | Size 16 above the best known plan |
|---|---|---|---|---|
| 1 s | 7.2 % | 4.7 % | 6.9 % | 18.4 % |
| 5 s | 4.8 % | 3.5 % | 4.8 % | 11.4 % |
| 10 s | 4.3 % | 3.9 % | 4.3 % | 9.7 % |
| 30 s | 2.9 % | 2.5 % | 3.3 % | 7.0 % |
| 60 s | 2.1 % | 2.0 % | 2.8 % | 5.7 % |

Luck alone gives at least as much. A second estimate, which subtracts the noise with a statistical model, still
gives about 4 % of true headroom, so this analysis did not settle the question. The
[40-train check](../2026-12-20-headroom-40-trains/index.md) of the same evening did, with a rule fixed in advance: it failed.

## Other findings

| Question | Result |
|---|---|
| Can the 12 features predict the best size? | Hardly: always taking size 16 costs 1.89 % per decision, the best model 1.83 % |
| How clear are the labels? (1,760) | In 51 % the gap to size 16 is smaller than its standard error |
| Try several sizes briefly, then keep the best | No gain: from -8.4 % to +0.4 % |
| Two cores for 5 s instead of one core for 10 s | +1.1 % better (standard error 0.6) |
| Three cores for 10 s instead of one for 30 s | +1.2 % better (standard error 0.6) |

## Literature screen

`literature/screened_papers.csv` lists 2,779 papers with title, year, DOI and how far each was read: 2,372 by title,
373 by abstract, 23 by the abstract page in detail and 11 in full.
