import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
e=pd.read_csv('/tmp/dl/x/results/evaluation/results.csv')
bf=e[e.method=='best_fixed']; fx=e[e.method.str.startswith('fixed:')]
rng=np.random.default_rng(0)
acts=['g2-random','g4-random','g8-random','g32-random']
for b in [1,5,10,30,60]:
    B=bf[bf.time_budget_seconds==b].pivot(index='scenario_seed',columns='solver_seed',values='final_delay').clip(lower=1)
    F=fx[fx.time_budget_seconds==b].pivot(index='scenario_seed',columns='method',values='final_delay').clip(lower=1)
    LB=np.log(B); s2=LB.var(axis=1,ddof=1).mean()  # pooled log noise var per run
    lm=LB.mean(axis=1)
    out=[]; mus={}; taus={}
    for a in acts:
        d=np.log(F['fixed:'+a])-lm
        noise=s2*(1+1/3)
        tau2=max(d.var(ddof=1)-noise,0)
        mus[a]=d.mean(); taus[a]=np.sqrt(tau2)
        out.append(f"{a}: mean {d.mean():+.3f} var {d.var(ddof=1):.4f} noise {noise:.4f} tau {np.sqrt(tau2):.3f}")
    # simulate true headroom: per scenario true diff ~ N(mu,tau), independent
    sims=[]
    for _ in range(2000):
        diffs=np.array([rng.normal(mus[a],taus[a],50) for a in acts])
        best=np.minimum(diffs.min(0),0)
        sims.append((1-np.exp(best)).mean())
    # and pure-noise oracle (tau=0)
    sims0=[]
    for _ in range(2000):
        diffs=np.array([mus[a]+rng.normal(0,np.sqrt(s2),50) for a in acts]); base=rng.normal(0,np.sqrt(s2/3),50)
        best=np.minimum(diffs.min(0)-base, rng.normal(0,np.sqrt(s2),50)-base)  # g16 seed0 run also a candidate
        sims0.append((1-np.exp(best)).mean())
    print(f"b={b} sigma_run {np.sqrt(s2):.3f} | "+" | ".join(out))
    print(f"   est. true headroom (de-noised) {np.mean(sims):.4f}; oracle gain expected from noise alone {np.mean(sims0):.4f}")
