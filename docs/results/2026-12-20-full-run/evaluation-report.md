# Evaluation report

## Mean delay left at the budget

| method | 1.0 | 5.0 | 10.0 | 30.0 | 60.0 |
|---|---|---|---|---|---|
| bandit | 347.6 | 309.3 | 314.9 | 289 | 288.5 |
| bandit_warm | 349.7 | 315.4 | 303.2 | 286.3 | 287.4 |
| best_fixed | 334.8 | 296.1 | 287.3 | 275.8 | 271.1 |
| learned | 349.2 | 299.1 | 305.8 | 275.8 | 271.1 |
| oracle | 321.1 | 286 | 275 | 266.9 | 263.9 |
| schedule | 343.8 | 304.1 | 286.9 | 280.1 | 271.9 |
| teacher | 282.6 | 263.1 | 254.1 | nan | nan |

The teacher runs on a subset of scenarios; compare it through the paired gains.

## Gain over the best fixed setting

- **bandit** does not clearly beat the best fixed setting at short budgets: mean gain -3.88%, 95 % lower bound -5.95% (50 scenarios).
  At long budgets it is possibly worse: mean gain -3.19%, bound -5.21%.
- **bandit_warm** does not clearly beat the best fixed setting at short budgets: mean gain -3.49%, 95 % lower bound -5.54% (50 scenarios).
  At long budgets it is possibly worse: mean gain -2.52%, bound -4.50%.
- **learned** does not clearly beat the best fixed setting at short budgets: mean gain -1.25%, 95 % lower bound -3.46% (50 scenarios).
  At long budgets it is non-inferior: mean gain -0.00%, bound -0.03%.
- **oracle** beats the best fixed setting at short budgets: mean gain 4.02%, 95 % lower bound 2.65% (50 scenarios).
  At long budgets it is non-inferior: mean gain 2.26%, bound 1.32%.
- **schedule** does not clearly beat the best fixed setting at short budgets: mean gain -1.66%, 95 % lower bound -3.14% (50 scenarios).
  At long budgets it is possibly worse: mean gain -0.74%, bound -1.69%.
- **teacher** does not clearly beat the best fixed setting at short budgets: mean gain 3.65%, 95 % lower bound -0.22% (10 scenarios).

## Per-budget tests (Wilcoxon, Holm-corrected)

| time_budget_seconds | scenarios | mean_gain | lower_bound | p_value | p_holm | method |
|---|---|---|---|---|---|---|
| 1 | 50 | -0.03984 | -0.06234 | 0.003866 | 0.01542 | bandit |
| 5 | 50 | -0.03098 | -0.05078 | 0.01214 | 0.02046 | bandit |
| 10 | 50 | -0.04551 | -0.07889 | 0.002747 | 0.01373 | bandit |
| 30 | 50 | -0.0308 | -0.05113 | 0.01023 | 0.02046 | bandit |
| 60 | 50 | -0.03292 | -0.05465 | 0.003855 | 0.01542 | bandit |
| 1 | 50 | -0.03651 | -0.06308 | 0.04946 | 0.1372 | bandit_warm |
| 5 | 50 | -0.04252 | -0.06484 | 0.00488 | 0.0244 | bandit_warm |
| 10 | 50 | -0.02575 | -0.0506 | 0.1501 | 0.1501 | bandit_warm |
| 30 | 50 | -0.02326 | -0.04158 | 0.03431 | 0.1372 | bandit_warm |
| 60 | 50 | -0.02705 | -0.04987 | 0.0394 | 0.1372 | bandit_warm |
| 1 | 50 | -0.02075 | -0.05073 | 0.8258 | 1 | learned |
| 5 | 50 | -0.005478 | -0.02586 | 0.6503 | 1 | learned |
| 10 | 50 | -0.01141 | -0.04058 | 0.2566 | 1 | learned |
| 30 | 50 | -9.357e-05 | -0.0005115 | 0.6547 | 1 | learned |
| 60 | 50 | 0 | 0 | 1 | 1 | learned |
| 1 | 50 | 0.0468 | 0.02561 | 0.0002313 | 0.0003055 | oracle |
| 5 | 50 | 0.03504 | 0.02131 | 0.0001233 | 0.0003055 | oracle |
| 10 | 50 | 0.0387 | 0.02541 | 5.54e-06 | 2.77e-05 | oracle |
| 30 | 50 | 0.02494 | 0.01429 | 7.481e-05 | 0.0002992 | oracle |
| 60 | 50 | 0.02031 | 0.0113 | 0.0001018 | 0.0003055 | oracle |
| 1 | 50 | -0.03059 | -0.05526 | 0.07432 | 0.2973 | schedule |
| 5 | 50 | -0.02124 | -0.04155 | 0.1847 | 0.5542 | schedule |
| 10 | 50 | 0.0019 | -0.01437 | 0.6075 | 1 | schedule |
| 30 | 50 | -0.01195 | -0.02815 | 0.6981 | 1 | schedule |
| 60 | 50 | -0.00292 | -0.01046 | 0.01092 | 0.05462 | schedule |
| 1 | 10 | 0.03415 | -0.01406 | 0.6953 | 1 | teacher |
| 5 | 10 | 0.02835 | -0.01583 | 0.7344 | 1 | teacher |
| 10 | 10 | 0.04712 | -0.002246 | 0.4961 | 1 | teacher |

Primary endpoint: per-scenario gain of `learned` over `best_fixed`, pooled over the
budgets below 30 s; it holds if the 95 % lower bound is above 0.
