import pandas as pd, numpy as np, warnings; warnings.filterwarnings('ignore')
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
t=pd.read_csv('/tmp/dl/x/results/train-sweep/results.csv')
t['delay_per_active']=t.initial_delay/t.num_active_trains
feats=['disruption_step','num_active_trains','broken_trains','breakdown_steps','initial_delay','delay_per_active']
sizes=[2,4,8,16,32]
for b in [1,5,10,30,60]:
    T=t[t.time_budget_seconds==b]
    P=T.pivot(index='scenario_seed',columns='group_size',values='total_delay').clip(lower=1)
    X=T.groupby('scenario_seed')[feats].first().loc[P.index]
    rel=np.log(P[[2,4,8,32]].values)-np.log(P[[16]].values)
    d8=rel[:,2]
    corr={f: np.corrcoef(X[f],d8)[0,1].round(2) for f in feats}
    orc=(1-np.exp(np.minimum(rel.min(1),0))).mean()
    # LOO ridge per-instance selector
    picks=[]
    for i in range(len(X)):
        tr=np.arange(len(X))!=i
        pred=[]
        for j in range(4):
            m=make_pipeline(StandardScaler(),Ridge(alpha=10)).fit(X.values[tr],rel[tr,j]); pred.append(m.predict(X.values[i:i+1])[0])
        pred=np.array(pred); j=pred.argmin()
        picks.append(j if pred[j]< -0.02 else -1)
    picks=np.array(picks)
    real=np.array([rel[i,p] if p>=0 else 0 for i,p in enumerate(picks)])
    print(f"b={b}: corr(g8-g16, feat) {corr}; oracle {orc:.3f}; LOO selector gain {(1-np.exp(real)).mean():+.4f}, deviates {np.mean(picks>=0):.2f}")
