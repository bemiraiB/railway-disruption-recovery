import json,re,statistics as st,sys
from collections import defaultdict
sys.path.insert(0,'/tmp/w/scripts');from cmp import comp
best=json.load(open('/tmp/w/best.json'))
L=lambda f:[json.loads(l) for l in open(f)]
W=L('/tmp/w/diag/runs.jsonl')+[dict(r,method='sprint') for r in L('/tmp/w/run/runs.jsonl') if r['case'].startswith('wab')]+[dict(r,method='dec23') for r in L('/tmp/w/runold/runs.jsonl')]
print('errors',sum('error' in r for r in W))
M=['dec23','prices_norace','repair_70','sprint']
for s in(60,10):
    for g in('wab_small','wab_large','wab'):
        D,S=defaultdict(list),defaultdict(list)
        for r in W:
            if r['limit']==s and r['case'].startswith(g): D[r['case'],r['method']].append(r['score']);S[r['case'],r['method']].append(r['padded'])
        if not D: continue
        print(f'--- {g} {s} s')
        for m in M:
            q=[c for c in best if (c,m) in D]
            if q: print(f"{m:14} cases {len(q)} runs/case {min(len(D[c,m]) for c in q)} gap {100*st.mean(st.mean(D[c,m])/best[c]['best']-1 for c in q):6.1f}%  at handover {100*st.mean(st.mean(S[c,m])/best[c]['best']-1 for c in q):6.1f}%  typical below best {sum(st.median(D[c,m])<best[c]['best'] for c in q)}")
        print('total dec23/sprint ',comp(D,'dec23','sprint'));print('start  prices_norace/repair_70',comp(D,'prices_norace','repair_70'));print('race   dec23/prices_norace',comp(D,'dec23','prices_norace'));print('time   repair_70/sprint',comp(D,'repair_70','sprint'))
def grp(c):
    if c.startswith('sp-'): return 'spare'
    if c.startswith('nor') or c.startswith('wab'): return 'public'
    return 'networks' if '_net' in c else 'lines'
I=L('/tmp/w/diagind/runs.jsonl');print('india errors',sum('error' in r for r in I),'longest',max(r.get('seconds',0) for r in I))
for g in('lines','networks','public','spare'):
    D,A,F=defaultdict(list),defaultdict(list),{}
    for r in I:
        if grp(r['case'])==g and 'score' in r: D[r['case'],r['method']].append(r['score']);A[r['case'],r['method']].append(r['score']-r['floor'])
    place=lambda c:re.sub(r'^sp-','',re.sub(r'(_net\d*)?_\d+$','',c))
    if D: print(g,len({c for c,_ in D}),'total',comp(D,'dec23','sprint',place),'| avoidable',comp(A,'dec23','sprint',place))
