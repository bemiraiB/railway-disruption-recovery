import numpy as np
rng=np.random.default_rng(1)
# params from a2 at 5s / 10s (log scale, relative to g16)
par={5:(0.070,[0.25,0.10,0.054,0.218],[0.167,0.122,0.109,0.190]),10:(0.067,[0.268,0.096,0.052,0.197],[0.170,0.115,0.103,0.179])}
for b,(s,mu,tau) in par.items():
  for tscale in [1.0,0.5,0.25]:
    true_g=[];hon=[];passes=0;R=1000
    for r in range(R):
        n=50
        d=np.column_stack([np.zeros(n)]+[rng.normal(mu[j],tau[j]*tscale,n) for j in range(4)])  # col0=g16
        true_oracle=(1-np.exp(np.minimum(d.min(1),0)))
        runs=d[:,:,None]+rng.normal(0,s,(n,5,4))
        gs=[]
        for A,Bs in [((0,1),(2,3)),((2,3),(0,1))]:
            pick=runs[:,:,list(A)].mean(2).argmin(1)
            score=runs[np.arange(n),pick][:,list(Bs)]; base=runs[:,0][:,list(Bs)]
            gs.append(1-np.exp(score.mean(1)-base.mean(1)))
        g=np.mean(gs,0)
        true_g.append(true_oracle.mean()); hon.append(g.mean())
        bs=[rng.choice(g,n).mean() for _ in range(300)]
        passes+= (g.mean()>=0.02) and (np.percentile(bs,2.5)>=0.005)
    print(f'b={b} tau x{tscale}: true oracle {np.mean(true_g):.4f}, honest(2/2) mean {np.mean(hon):.4f} sd {np.std(hon):.4f}, P(pass step1) {passes/R:.2f}')
