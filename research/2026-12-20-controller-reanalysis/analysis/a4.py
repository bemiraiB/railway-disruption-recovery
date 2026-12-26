import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import HistGradientBoostingRegressor, ExtraTreesRegressor
L=pd.concat([pd.read_csv('/tmp/dl/x/results/labels/labels.csv'),pd.read_csv('/tmp/dl/x/results/labels-dagger/labels.csv')]).reset_index(drop=True)
acts=['g2-random','g4-random','g8-random','g16-random','g32-random']
F=L[[c for c in L.columns if c.startswith('f_')]].values
C=L[['cost_'+a for a in acts]].values; base=C[:,3]
R=(C-C.min(1,keepdims=True))/np.maximum(base,1)[:,None]
g=L.scenario_seed.values
def cvpred(make):
    P=np.zeros_like(R)
    for tr,te in GroupKFold(5).split(F,groups=g):
        for j in range(5):
            m=make(); m.fit(F[tr],R[tr,j]); P[te,j]=m.predict(F[te])
    return P
models={'ridge10':lambda: make_pipeline(StandardScaler(),Ridge(alpha=10)),
        'hgb':lambda: HistGradientBoostingRegressor(max_depth=3,learning_rate=0.05,max_iter=200,min_samples_leaf=40),
        'extratrees':lambda: ExtraTreesRegressor(300,min_samples_leaf=20,n_jobs=2,random_state=0)}
idx=np.arange(len(R))
print('always base', R[:,3].mean().round(5), ' perfect', 0)
for k,mk in models.items():
    P=cvpred(mk)
    row=[]
    for margin in [0,0.0025,0.005,0.01,0.02]:
        pick=P.argmin(1); adv=P[:,3]-P[idx,pick]
        pick=np.where(adv>margin,pick,3)
        row.append(f"m={margin}: {R[idx,pick].mean():.5f} dev {np.mean(pick!=3):.2f}")
    print(k,' | '.join(row))
