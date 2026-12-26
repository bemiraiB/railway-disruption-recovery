# Training-free options from saved data: parallel portfolios (k cores) and single-core time-split restarts
import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
e=pd.read_csv('/tmp/dl/x/results/evaluation/results.csv')
bf=e[e.method=='best_fixed']; fx=e[e.method.str.startswith('fixed:')]
rng=np.random.default_rng(0)
def ci(g):
    bs=[rng.choice(g,len(g)).mean() for _ in range(2000)]; return np.mean(g),np.percentile(bs,2.5)
for b in [1,5,10,30,60]:
    B=bf[bf.time_budget_seconds==b].pivot(index='scenario_seed',columns='solver_seed',values='final_delay')
    F=fx[fx.time_budget_seconds==b].pivot(index='scenario_seed',columns='method',values='final_delay')
    base=B.mean(axis=1).clip(lower=1)
    opts={
     '2 cores, size16 x2 seeds': pd.concat([B[1],B[2]],axis=1).min(axis=1),
     '3 cores, size16 x3 seeds': B.min(axis=1),
     '2 cores, size16 + size8': pd.concat([B[1],F['fixed:g8-random']],axis=1).min(axis=1),
     '3 cores, 16,16 + 8': pd.concat([B[1],B[2],F['fixed:g8-random']],axis=1).min(axis=1),
     '4 cores, 16,16,16 + 8': pd.concat([B[0],B[1],B[2],F['fixed:g8-random']],axis=1).min(axis=1),
    }
    out=[]
    for k,v in opts.items():
        m,lo=ci(((base-v)/base).values); out.append(f"{k}: {m*100:+.1f}% (LB {lo*100:+.1f})")
    print(f"b={b}: "+' | '.join(out))
# single-core time split: two half-budget runs (g16, g8 as independent seeds) using anytime curves
c=pd.read_csv('/tmp/dl/x/results/train-sweep/anytime_curves.csv')
cur={k:(d.elapsed_seconds.values,d.total_delay.values) for k,d in c.groupby(['scenario_seed','group_size'])}
def at(s,g,t):
    e_,v=cur[(s,g)]; i=np.searchsorted(e_,t,side='right')-1; return v[max(i,0)]
S=sorted({k[0] for k in cur})
for B_ in [1,5,10,30]:
    g=[(at(s,16,B_)-min(at(s,16,B_/2),at(s,8,B_/2)))/max(at(s,16,B_),1) for s in S]
    print('single core, two half-time runs (16 and 8) vs one full size-16 run, b=',B_, f"{np.mean(g)*100:+.1f}%")
