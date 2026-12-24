import csv,sys,collections,random
D=collections.defaultdict(lambda:collections.defaultdict(list)); bad=0; got=collections.Counter(); tot=collections.Counter()
for f in sys.argv[1:]:
    for r in csv.DictReader(open(f)):
        k=r['variant']+'@'+r['budget']; D[k][(f,r['sc'])].append((float(r['net']),float(r['late']))); bad+=bool(r['err']); got[k]+=int(r['adopted']); tot[k]+=1
m={k:{s:[sum(x[i] for x in v)/len(v) for i in (0,1)] for s,v in d.items()} for k,d in D.items()}
S=sorted(next(iter(m.values())))
print('invalid plans',bad)
for k in m: print(k,'net %.0f late %.0f'%tuple(sum(m[k][s][i] for s in S)/len(S) for i in (0,1)),'better than safe plan',got[k],'/',tot[k])
A='anchor5@10.0'
for k in m:
    if k==A: continue
    for i,nm in ((0,'net'),(1,'late')):
        f=lambda q:100*(sum(m[A][s][i] for s in q)/sum(m[k][s][i] for s in q)-1)
        rng=random.Random(1); b=sorted(f([rng.choice(S) for _ in S]) for _ in range(4000))
        print(f'new vs {k} {nm}: {f(S):+.1f}% (95% {b[100]:+.1f} to {b[3899]:+.1f}), better in {sum(m[A][s][i]<m[k][s][i] for s in S)}/{len(S)}')
