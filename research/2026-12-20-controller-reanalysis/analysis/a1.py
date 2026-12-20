import pandas as pd, numpy as np
e=pd.read_csv('/tmp/dl/x/results/evaluation/results.csv')
bf=e[e.method=='best_fixed']
fx=e[e.method.str.startswith('fixed:')]
for b in [1,5,10,30,60]:
    B=bf[bf.time_budget_seconds==b].pivot(index='scenario_seed',columns='solver_seed',values='final_delay')
    F=fx[fx.time_budget_seconds==b].pivot(index='scenario_seed',columns='method',values='final_delay')
    m=B.mean(1)
    rel_sd=(B.std(1,ddof=1)/m).replace([np.inf],np.nan)
    g16s0=F['fixed:g16-random']; 
    orc=F.min(1)
    gain=(m-orc)/m
    gain0=(B[0]-orc)/B[0]
    # luck-only: min over 3 seeds of g16 vs mean
    luck=(m-B.min(1))/m
    best=F.idxmin(1).str.replace('fixed:','').value_counts().to_dict()
    # how close are seed0 of best_fixed and fixed:g16
    same=(B[0]==g16s0).mean()
    print(f"b={b}: g16 seed-to-seed rel sd median {rel_sd.median():.3f} mean {rel_sd.mean():.3f}; oracle gain vs mean3 {gain.mean():.4f}, vs seed0 {gain0.mean():.4f}; luck(min of 3 g16 seeds) {luck.mean():.4f}; picks {best}; bf seed0==fixed g16 {same:.2f}")
