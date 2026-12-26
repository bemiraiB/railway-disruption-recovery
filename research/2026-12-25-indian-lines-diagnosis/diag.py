import json,collections,math,random,os
R=collections.defaultdict(lambda:collections.defaultdict(list));F={}
for d in('t10','d10','dh','d60'):
    p=f'/tmp/w/{d}/runs.jsonl'
    if not os.path.exists(p):continue
    for r in map(json.loads,open(p)):
        if 'error' in r:print(d,r['case'],r['method'],r['error']);continue
        m=r['method']+('60' if d=='d60' else '')+('H' if d=='dh' else '');R[r['case']+('H' if d=='dh' else '')][m].append(r['score']);F[r['case']+('H' if d=='dh' else '')]=r['floor']
def cmp(a,b,cs,o=0):
    L=collections.defaultdict(list)
    for c in cs:
        if a in R[c] and b in R[c]:
            z=(F[c]-1) if o else 0
            L[c[:7]].append(math.log(max(1,sum(R[c][a])/len(R[c][a])-z)/max(1,sum(R[c][b])/len(R[c][b])-z)))
    v=[sum(x)/len(x) for x in L.values()];g=random.Random(0);B=sorted(sum(g.choices(v,k=len(v)))/len(v) for _ in range(5000));p=lambda x:round(100*(math.exp(x)-1),1)
    return f"{a} vs {b}: {p(sum(v)/len(v))}% ({p(B[125])} to {p(B[4874])}) {sum(x<0 for x in v)}/{len(v)}"
C=[c for c in R if c[-1]!='H'];H=[c for c in R if c[-1]=='H']
for a,b in [('mixpush','mix'),('mixpush','push'),('pushO','push'),('mixO','mix'),('lnsO','lns'),('mixO','pushO'),('pushO60','pushO'),('pushO60','mix'),('pushO60','lns2')]:
    if any(a in R[c] for c in C):print(cmp(a,b,C),'| above floor',cmp(a,b,C,1).split(': ')[1])
print('HARD');
for b in('lnsH','lns2H','pushH'):print(cmp('mixH',b,H),'| above',cmp('mixH',b,H,1).split(': ')[1])
print('mean min', {m:round(sum(sum(R[c][m])/len(R[c][m]) for c in H)/len(H)/60) for m in('mixH','lnsH','lns2H','pushH')},'floor',round(sum(F[c] for c in H)/len(H)/60))
