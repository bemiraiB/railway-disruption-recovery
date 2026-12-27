"""Usage: eval.py DIR(with j k tst r p) SPRINTNAME... ; lateness minutes per train by class, weighted total; vs charts a,b,c. Practice only."""
import json,sys,glob,os,collections,math
d=sys.argv[1];J=sys.argv[2];W={1:12,2:6,3:4,4:3};S={1:8,2:4,3:2,4:1}
rows=collections.defaultdict(lambda:collections.defaultdict(list))
cs=sorted(os.path.basename(f)[:-4] for f in glob.glob(d+'/tst/*.txt'))
due={}
def cls(c):return [int(l.split()[0]) for l in open(f'{d}/k/{c}.txt')]
def ev(c,f):
    p=json.load(open(f));t={(e['train'],e['operation']):e['time'] for e in p['events']};return [max(0,t[n,q]-u)/60 for n,q,u in due[c]]
for c in cs:
    due[c]=[(o['train'],o['operation'],o['threshold']) for o in json.load(open(f'{J}/{c}.json'))['objective']]
ms=['a','b','c','d']+sorted({r['method'] for r in map(json.loads,open(d+'/r/runs.jsonl'))})
for g in(0,1):
    k=[c for c in cs if ('_net' in c)==g];n=collections.Counter(x for c in k for x in cls(c));print('networks' if g else 'lines',dict(n))
    tot={};A={}
    for m in ms:
        a=collections.Counter()
        for c in k:
            fs=[f'{d}/p/{c}.{m}.json'] if len(m)==1 else glob.glob(f'{d}/r/{c}.{m}.[0-9].json')
            q=cls(c);w=0
            for f in fs:
                for x,v in zip(q,ev(c,f)):a[x]+=v/len(fs);w+=W[x]*v/len(fs)
            tot[m,c]=max(w,.01)
        A[m]=a
    for m in ms:
        a=A[m];print(f"  {m:10}",' '.join(f"{a[x]/n[x]:7.1f}" for x in(1,2,3,4)),f"total {sum(a.values()):8.0f} weighted {sum(W[x]*a[x] for x in a)/12:8.0f} | mean log vs a,b,c %",[round(100*(math.exp(sum(math.log(tot[m,c]/tot[z,c]) for c in k)/len(k))-1),1) for z in 'abc'])
