import subprocess,json,glob,os,collections,math,sys
from concurrent.futures import ThreadPoolExecutor
V={'timetable order':None}
for o in('class','time'):
    for b in('class','first','last'):
        for l in(0,1800):V[f'{o} broken={b} limit={l}']=[f'order={o}',f'broken={b}',f'limit={l}']
cs=sorted(os.path.basename(f)[:-4] for f in glob.glob('k/*.txt'));old=collections.defaultdict(list);first={};fl={}
for r in map(json.loads,open('../fin/r/runs.jsonl')):
    if r['method']=='sprint':old[r['case']].append(r['score']);first[r['case']]=r['first'];fl[r['case']]=r['floor']
def run(a):
    c,v=a
    if V[v] is None:return c,v,first[c],0
    r=json.loads(subprocess.run(['./controller',f'../fin/tst/{c}.txt',f'p/{c}.{list(V).index(v)}.json',f'k/{c}.txt',*V[v]],capture_output=True,text=True).stdout);return c,v,r.get('score'),r.get('seconds')
R=collections.defaultdict(dict);T=0
for c,v,s,t in ThreadPoolExecutor(4).map(run,[(c,v) for c in cs for v in V]):R[v][c]=s;T=max(T,t or 0)
for g in(0,1):
    k=[c for c in cs if ('_net' in c)==g];S=sum(sum(old[c])/len(old[c]) for c in k);print('networks' if g else 'lines',len(k),'sprint',round(S/60),'floor',round(sum(fl[c] for c in k)/60))
    for v in V:print(f"  {v:38} {sum(R[v][c] for c in k)/60:8.0f} min  sprint {100*(math.exp(sum(math.log(sum(old[c])/len(old[c])/R[v][c]) for c in k)/len(k))-1):6.1f}%")
print('longest',T)
