import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
L=pd.concat([pd.read_csv('/tmp/dl/x/results/labels/labels.csv').assign(src='walk'),pd.read_csv('/tmp/dl/x/results/labels-dagger/labels.csv').assign(src='dagger')])
acts=['g2-random','g4-random','g8-random','g16-random','g32-random']
C=L[['cost_'+a for a in acts]].values; S=L[['sem_'+a for a in acts]].values
base=C[:,3]; best=C.min(1); bi=C.argmin(1)
gap=(base-best)/np.maximum(base,1)
print('rows',len(L)); print('teacher_action counts\n',L.teacher_action.value_counts())
print('argmin counts', pd.Series(np.array(acts)[bi]).value_counts().to_dict())
z=(base-best)/np.sqrt(S[:,3]**2+S[np.arange(len(S)),bi]**2+1e-9)
for lo,hi in [(0,1),(1,2),(2,3),(3,99)]:
    m=(z>=lo)&(z<hi)&(bi!=3); print(f'z in [{lo},{hi}): {m.mean():.3f} of rows, mean gap {gap[m].mean() if m.any() else 0:.4f}')
print('mean regret of always-base', gap.mean(), ' of rows where best!=base frac', (bi!=3).mean())
print('mean gap by budget:\n', pd.Series(gap).groupby(L.budget_seconds.values).mean())
print('mean gap by epoch:\n', pd.Series(gap).groupby(L.epoch.values).mean().round(4).to_dict())
print('median sem/base rel', np.median(S[:,3]/np.maximum(base,1)))
# relative base cost gap vs best per action
for i,a in enumerate(acts): print(a, 'mean rel cost vs base', np.mean((C[:,i]-base)/np.maximum(base,1)).round(4))
