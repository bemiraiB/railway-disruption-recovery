import pandas as pd,numpy as np
r=pd.read_csv('/root/fl/test/runs.csv')
print(len(r),'invalid',r.plan_error.fillna('').ne('').sum(), r.groupby('method').seconds.max().to_dict())
def cmp(t,a,b):
  x=r[r.trains==t].groupby(['method','scenario_seed']).final_delay.mean()
  l=np.log(x[a]/x[b]).to_numpy(); m=l[np.random.default_rng(0).integers(0,len(l),(10000,len(l)))].mean(1)
  f=lambda v:round(100*(np.exp(v)-1),1)
  print(t,a,'vs',b,f(l.mean()),[f(v) for v in np.percentile(m,[2.5,97.5])],f'{(l<0).sum()}/{len(l)}','means',round(x[a].mean()),round(x[b].mean()),'worst',f(l.max()))
for t in (400,200):
  for a,b in (('arp_order','arp_trains'),('arp_order','lns_8'),('arp_order','lns_4'),('arp_trains','lns_8'),('arp_trains','lns_4'),('arp_order_30s','arp_trains_30s'),('arp_order_30s','lns_8')): cmp(t,a,b)
for m in ('arp_order','arp_trains'):
  q=r[(r.trains==400)&(r.method==m)]; print(m,'pricing not feasible',(~q.pricing_feasible.astype(str).str.contains('1')).sum(),'of',len(q))
x=r[(r.trains==400)&r.method.isin(['arp_order','arp_trains'])].pivot_table(index='scenario_seed',columns='method',values='final_delay');print(x.round())
