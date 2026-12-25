"""Final analysis, railway problems. Usage: finan.py runs.jsonl"""
import json,sys,collections,math,random
R=collections.defaultdict(lambda:collections.defaultdict(list));F={};slow=0;err=0;H=collections.defaultdict(list)
for r in map(json.loads,open(sys.argv[1])):
    if 'error' in r:err+=1;print(r);continue
    R[r['case']][r['method']].append(r['score']);F[r['case']]=r['floor'];slow=max(slow,r['seconds'])
    H[r['method']].append(r.get('handed_over',0))
def group(c):
    if c.startswith('sp-'):return 'spare'
    if c.startswith('nor'):return 'public'
    return 'networks' if '_net' in c else 'lines'
def site(c):return c.replace('sp-','').rsplit('_',1)[0].replace('_net2','').replace('_net3','')
a=lambda c,m:sum(R[c][m])/len(R[c][m]);rng=random.Random(1)
print('runs',sum(len(v) for c in R.values() for v in c.values()),'errors',err,'longest',slow)
for g in('lines','networks','public','spare'):
    cs=[c for c in R if group(c)==g];print(f"\n{g}: {len(cs)} problems, unavoidable {sum(F[c] for c in cs)/60:.0f} min, sprint {sum(a(c,'sprint') for c in cs)/60:.0f} min")
    for m in('old_sprint','lns','lns2','push','lns_h','lns2_h','push_h'):
        o=[]
        for w in(0,1):
            L=collections.defaultdict(list)
            for c in cs:
                f=(F[c]-1)*w;L[site(c)].append(math.log(max(1,a(c,'sprint')-f)/max(1,a(c,m)-f)))
            v=[sum(x)/len(x) for x in L.values()];b=sorted(sum(rng.choices(v,k=len(v)))/len(v) for _ in range(10000));p=lambda x:100*(math.exp(x)-1)
            o.append(f"{p(sum(v)/len(v)):6.1f}% ({p(b[250]):.1f} to {p(b[9749]):.1f}, {sum(x<0 for x in v)}/{len(v)})")
        print(f"  sprint vs {m:10} {sum(a(c,m) for c in cs)/60:7.0f} min  total {o[0]}  avoidable {o[1]}")
print({m:round(sum(v)/len(v),2) for m,v in H.items()})
