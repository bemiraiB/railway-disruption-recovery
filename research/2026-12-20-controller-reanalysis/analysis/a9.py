# Best-known solution per scenario (min over all methods/seeds/budgets in run 1) vs size-16 mean at each budget
import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
e=pd.read_csv('/tmp/dl/x/results/evaluation/results.csv')
best=e.groupby('scenario_seed').final_delay.min()
init=e.groupby('scenario_seed').initial_delay.first()
bf=e[e.method=='best_fixed']
for b in [1,5,10,30,60]:
    m=bf[bf.time_budget_seconds==b].groupby('scenario_seed').final_delay.mean()
    gap=((m-best)/m.clip(lower=1))
    print(f"b={b}: g16 mean {m.mean():.1f}, best-known {best.mean():.1f}, mean gap to best-known {gap.mean()*100:.1f}% (median {gap.median()*100:.1f}%), g16 share of initial {((m/init).mean())*100:.1f}%")
print('best-known share of initial', (best/init).mean()*100)
print('scenarios where best-known delay is 0:', (best==0).sum())
