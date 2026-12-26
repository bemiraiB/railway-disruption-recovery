# Equal-CPU check: k-core portfolio at T vs one run at k*T (size 16, 3 seeds)
import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
e=pd.read_csv('/tmp/dl/x/results/evaluation/results.csv'); bf=e[e.method=='best_fixed']
P={b:bf[bf.time_budget_seconds==b].pivot(index='scenario_seed',columns='solver_seed',values='final_delay') for b in [1,5,10,30,60]}
rng=np.random.default_rng(0)
for k,T,kT in [(2,5,10),(3,10,30),(2,30,60),(3,1,None)]:
    if kT is None: continue
    port=P[T].iloc[:,:k].min(axis=1) if k==3 else pd.concat([P[T][1],P[T][2]],axis=1).min(axis=1)
    single=P[kT].mean(axis=1).clip(lower=1)
    g=((single-port)/single).values
    print(f"{k} cores x {T}s vs 1 core x {kT}s: {g.mean()*100:+.2f}% (se {g.std(ddof=1)/np.sqrt(len(g))*100:.2f})")
