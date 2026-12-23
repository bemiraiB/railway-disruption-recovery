import sys,os,json,glob,statistics as st; sys.path.insert(0,os.path.expanduser('~/diag'))
from cmp import *
runs=[json.loads(l) for l in open(H+'displib/results/runs.jsonl')]
for c in [f'nor5_{g}_{k}' for g in ('small','large') for k in range(1,6)]:
  T,due=load(c);b=routes(ev(glob.glob(H+f'd/best/{c}_*')[0]))
  L=sorted(((b[i][-1][1]-due[i],i) for i in b),reverse=True); v,i=L[0]
  if c in('nor5_small_1','nor5_large_4'):
    print(c,'top',L[:4],'solo',solo(T[i])-due[i]);
    prev=None
    big=max(range(len(b[i])-1),key=lambda k:b[i][k+1][1]-b[i][k][1]-T[i][b[i][k][0]]['min_duration'])
    for k in range(max(0,big-1),big+3):
      o,t=b[i][k];print('  op',o,'t',t,T[i][o])
    r=T[i][b[i][big+1][0]].get('resources');
    alts={x['resource'] for s in T[i][b[i][big][0]]['successors'] for x in T[i][s].get('resources',[])}
    for j in b:
      for k in range(len(b[j])-1):
        o,t=b[j][k]
        if j!=i and any(x['resource'] in alts for x in T[j][o].get('resources',[])) and b[j][k+1][1]-t>15000: print('  blocker train',j,'op',T[j][o],'from',t,'to',b[j][k+1][1])
  R={}
  for m in ('ours_10','ours_60','lns8_30','lns16_30'):
    x=[]
    for r in runs:
      if r['case']==c and r['method']==m:
        a=routes(ev(H+f"displib/results/{c}.{m}.{r['seed']}.json")); x.append((r['score']-max(0,a[i][-1][1]-due[i]), a[i][-1][1]-due[i]))
    R[m]=(round(st.mean(y[0] for y in x)),[y[1] for y in x])
  print(c,'big',v,'best rest',L and sum(max(0,x) for x,_ in L)-v,R)
