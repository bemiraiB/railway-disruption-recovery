import json,sys,collections,math,random
def go(d,kind=None,above=False):
    t=collections.defaultdict(list);F={}
    for r in map(json.loads,open(d+'/runs.jsonl')):
        if 'error' in r: print('ERROR',r);continue
        if kind and kind not in r['case']:continue
        t[r['case'],r['method']].append(r['score']);F[r['case']]=r['floor']
    cases=sorted({c for c,_ in t});out={}
    for m in('lns','lns2','push'):
        L=collections.defaultdict(list)
        for c in cases:
            o=F[c]-1 if above else 0
            a,b=[max(1,sum(t[c,x])/len(t[c,x])-o) for x in('mix',m)]
            L[c.rsplit('_',2)[0]].append(math.log(a/b))
        v=[sum(x)/len(x) for x in L.values()];rng=random.Random(0)
        B=sorted(sum(rng.choices(v,k=len(v)))/len(v) for _ in range(10000));p=lambda x:round(100*(math.exp(x)-1),2)
        out[m]=(p(sum(v)/len(v)),p(B[250]),p(B[9749]),f"{sum(x<0 for x in v)}/{len(v)} lines",{k:p(sum(x)/len(x)) for k,x in L.items()})
    tot={m:round(sum(sum(t[c,m])/len(t[c,m]) for c in cases)/len(cases)/60) for m in('mix','lns','lns2','push')}
    print(d,kind,'above floor' if above else '','mean lateness (train-minutes)',tot,'floor',round(sum(F.values())/len(F)/60))
    for m,x in out.items():print('  mix vs',m,x)
for d in sys.argv[1:]:
    R=[json.loads(x) for x in open(d+'/runs.jsonl')];print(d,len(R),'runs, longest',max(r['seconds'] for r in R),'slowest first',max(r['first_seconds'] for r in R),'lns2 unsolved',sum(r['method']=='lns2' and r['collisions'][1]>0 for r in R))
    go(d);go(d,above=True);go(d,'day');go(d,'breakdown')
