import json,glob,os,collections,statistics as st
H=os.path.expanduser('~/')
def load(c): 
  p=json.load(open(H+f'd/in/{c}.json')); return p['trains'],{o['train']:o['threshold'] for o in p['objective']}
def ev(f): return json.load(open(f))['events']
def routes(e):
  R=collections.defaultdict(list)
  for x in e: R[x['train']].append((x['operation'],x['time']))
  return R
def replay(T,due,E,pad):
  last={}; rel={}
  for e in E:
    i,o=e['train'],e['operation']; op=T[i][o]; t=op.get('start_lb',0)
    if i in last: po,pt=last[i]; t=max(t,pt+T[i][po]['min_duration'])
    for r in op.get('resources',[]):
      k,j=rel.get(r['resource'],(0,i)); t=max(t,k+(pad if k and j!=i else 0))
    if i in last:
      for r in T[i][last[i][0]].get('resources',[]): rel[r['resource']]=(t,i)
    last[i]=(o,t)
  return sum(max(0,last[i][1]-due[i]) for i in last)
def solo(t):
  e=[None]*len(t); e[0]=0
  for i,o in enumerate(t):
    if e[i] is None: continue
    for s in o['successors']:
      v=max(e[i]+o['min_duration'],t[s].get('start_lb',0)); e[s]=v if e[s] is None else min(e[s],v)
  return e[-1]
if __name__=='__main__':
 for c in [f'nor5_{g}_{k}' for g in ('small','large') for k in range(1,6)]:
  T,due=load(c); best=glob.glob(H+f'd/best/{c}_*')[0]; B=ev(best)
  runs=[json.loads(l) for l in open('results/runs.jsonl')]; r=min((x for x in runs if x['case']==c and x['method']=='ours_60'),key=lambda x:x['score'])
  A=ev(f"results/{c}.ours_60.{r['seed']}.json"); a=routes(A); b=routes(B)
  la={i:max(0,a[i][-1][1]-due[i]) for i in a}; lb={i:max(0,b[i][-1][1]-due[i]) for i in b}
  d=sorted((la[i]-lb[i] for i in la),reverse=True); tot=sum(d)
  def tr(i,R): return [T[i][o]['resources'][0]['resource'] for o,_ in R[i] if T[i][o].get('resources')]
  diffroute=sum(tr(i,a)!=tr(i,b) for i in a)
  print(c,'best',sum(lb.values()),'pad1',replay(T,due,B,1),'ours',sum(la.values()),'| gap',tot,'worse',sum(x>0 for x in d),'better',sum(x<0 for x in d),'sum+',sum(x for x in d if x>0),'sum-',sum(x for x in d if x<0),'top5',d[:5],'late best/ours',sum(v>0 for v in lb.values()),sum(v>0 for v in la.values()),'route differs',diffroute,'max late',max(lb.values()),max(la.values()))
