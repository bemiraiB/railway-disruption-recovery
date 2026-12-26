import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
e=pd.read_csv('/tmp/dl/x/results/evaluation/results.csv')
bf=e[e.method=='best_fixed']; fx=e[e.method.str.startswith('fixed:')]
P={b:bf[bf.time_budget_seconds==b].pivot(index='scenario_seed',columns='solver_seed',values='final_delay') for b in [1,5,10,30,60]}
F={b:fx[fx.time_budget_seconds==b].pivot(index='scenario_seed',columns='method',values='final_delay') for b in [1,5,10,30,60]}
for b in [1,5,10,30,60]:
    B=P[b]; m=B.mean(1); v=B.min(1); g=(m-v)/m
    orc=(m-F[b].min(1))/m
    print(b,'port3 mean-of-ratios %.4f ratio-of-sums %.4f median %.4f sd %.4f | oracle sd %.4f se %.4f'%(g.mean(),(m.sum()-v.sum())/m.sum(),g.median(),g.std(),orc.std(),orc.std()/np.sqrt(50)), 'min delay',B.values.min())
# CPU-equal: 3 cores x T vs 1 core x 3T ; 2 cores x 30 vs 1 core x 60
for (bp,k,bs) in [(10,3,30),(30,2,60),(5,2,10),(30,3,60)]:
    v=P[bp].iloc[:,:k].min(1); s=P[bs].mean(1); g=(s-v)/s
    print(f'{k} cores x {bp}s vs 1 core x {bs}s: {g.mean()*100:+.2f}% (se {g.std()/np.sqrt(50)*100:.2f})')
# single seed 1-core equal time  T vs portfolio
