import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
c=pd.read_csv('/tmp/dl/x/results/train-sweep/anytime_curves.csv')
print(len(c), c.groupby(['scenario_seed','group_size']).size().describe()[['min','max']].to_dict())
curves={}
for (s,g),d in c.groupby(['scenario_seed','group_size']):
    curves[(s,g)]=(d.elapsed_seconds.values,d.total_delay.values)
def at(s,g,t):
    e,v=curves[(s,g)]; i=np.searchsorted(e,t,side='right')-1
    return v[max(i,0)]
seeds=sorted({k[0] for k in curves})
for B in [1,5,10,30]:
    for cand in [(8,16),(4,8,16)]:
        res=[]
        for f in [0.05,0.1,0.2,0.3]:
            k=len(cand); p=f*B/k; gains=[]
            for s in seeds:
                early={g:at(s,g,p) for g in cand}
                w=min(cand,key=lambda g:(early[g],g!=16))
                fin=at(s,w,B-(k-1)*p); base=at(s,16,B)
                gains.append((base-fin)/max(base,1))
            res.append(f"f={f}: {np.mean(gains):+.4f} (se {np.std(gains)/np.sqrt(len(gains)):.4f})")
        print(B,cand,' | '.join(res))
