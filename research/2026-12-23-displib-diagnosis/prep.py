import sys,json,glob,os; sys.path.insert(0,os.path.expanduser('~/diag'))
from cmp import *
D=H+'diag/data/'; os.makedirs(D,exist_ok=True)
def padded(T,E):
  last={};rel={};P={}
  for e in E:
    i,o=e['train'],e['operation'];op=T[i][o];t=op.get('start_lb',0)
    if i in last: po,pt=last[i];t=max(t,pt+T[i][po]['min_duration'])
    for r in op.get('resources',[]):
      k,j=rel.get(r['resource'],(-1,i)); t=max(t,k+(1 if j!=i else 0))
    if i in last:
      for r in T[i][last[i][0]].get('resources',[]): rel[r['resource']]=(t,i)
    last[i]=(o,t);P.setdefault(i,[]).append((o,t))
  return P
def dump(P,f): open(f,'w').write('\n'.join(str(len(P[i]))+' '+' '.join(f'{o} {t}' for o,t in P[i]) for i in sorted(P))+'\n')
runs=[json.loads(l) for l in open(H+'displib/results/runs.jsonl')]
for c in [f'nor5_{g}_{k}' for g in ('small','large') for k in range(1,6)]:
  T,due=load(c);B=padded(T,ev(glob.glob(H+f'd/best/{c}_*')[0]))
  r=min((x for x in runs if x['case']==c and x['method']=='ours_60'),key=lambda x:x['score'])
  A=padded(T,ev(H+f"displib/results/{c}.ours_60.{r['seed']}.json"))
  dump(B,D+c+'.best');dump(A,D+c+'.ours')
  # best routes only
  tr={};L=[]
  for i,t in enumerate(T):
    R=[o for o,_ in B[i]];L.append(f'{len(R)} {due[i]}')
    for k,o in enumerate(R):
      op=t[o];h=op.get('resources',[]);x=tr.setdefault(h[0]['resource'],len(tr)) if h else -1
      L.append(f"{op.get('start_lb',0)} {op['min_duration']} {x} "+('0' if k==len(R)-1 else f'1 {k+1}'))
  open(D+c+'.routes.txt','w').write(f'{len(T)} {len(tr)}\n'+'\n'.join(L)+'\n')
