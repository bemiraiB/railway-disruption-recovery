"""Final comparison: check all plans, total lateness and lateness per class. Run from /tmp/w/fc."""
import sys,json,glob,os,collections,math,random;sys.path.insert(0,'/tmp/w/scripts')
from check import check
from multiprocessing import Pool
def one(c):
    case=json.load(open(f'j/{c}.json'));k=[int(l.split()[0]) for l in open(f'k/{c}.txt')];o={};bad=0
    due={x['train']:(x['operation'],x['threshold']) for x in case['objective']}
    for m,fs in(('sprint',[f'r/{c}.sprint.{s}.json' for s in(0,1)]),('rules',[f'p/{c}.rules.0.json']),('fcfs',[f'p/{c}.fcfs.0.json'])):
        for f in fs:
            p=json.load(open(f));bad+=bool(check(case,p));t={(e['train'],e['operation']):e['time'] for e in p['events']}
            for n,(q,d) in due.items():
                v=max(0,t[n,q]-d)/60/len(fs);o[m,k[n]]=o.get((m,k[n]),0)+v
    return c,o,collections.Counter(k),bad
R=Pool(4).map(one,sorted(os.path.basename(f)[:-5] for f in glob.glob('j/*.json')))
runs=[json.loads(l) for l in open('r/runs.jsonl')]
print(len(R),'problems, plans',4*len(R),'bad',sum(r[3] for r in R),'errors',sum('error' in r for r in runs),'longest',max(r['seconds'] for r in runs))
fl={r['case']:r['floor']/60 for r in runs};rng=random.Random(1);N={1:'Rajdhani, Shatabdi, Duronto',2:'superfast, mail, express',3:'passenger, MEMU',4:'goods'}
p=lambda x:100*(math.exp(x)-1)
for g,name in((0,'lines'),(1,'networks')):
    S=[r for r in R if ('_net' in r[0])==g];print(f"\n{name}: {len(S)} problems, unavoidable {sum(fl[r[0]] for r in S):.0f} min")
    tot=lambda r,m:sum(v for (a,_),v in r[1].items() if a==m)
    print('  total minutes',{m:round(sum(tot(r,m) for r in S)) for m in('sprint','rules','fcfs')})
    for m in('rules','fcfs'):
        for w in(0,1):
            L=collections.defaultdict(list)
            for r in S:f=w*fl[r[0]];L[r[0].rsplit('_',1)[0].split('_net')[0]].append(math.log(max(1/60,tot(r,'sprint')-f)/max(1/60,tot(r,m)-f)))
            v=[sum(x)/len(x) for x in L.values()];b=sorted(sum(rng.choices(v,k=len(v)))/len(v) for _ in range(10000))
            print(f"  sprint vs {m} {'avoidable' if w else 'total':9} {p(sum(v)/len(v)):6.1f}% ({p(b[250]):.1f} to {p(b[9749]):.1f}) better on {sum(x<0 for x in v)}/{len(v)} places, {sum(tot(r,'sprint')<tot(r,m) for r in S)}/{len(S)} problems")
    for k in N:
        n=sum(r[2][k] for r in S)
        if n:print(f"  {N[k]:28} {n:5} trains, minutes late per train:",{m:round(sum(r[1].get((m,k),0) for r in S)/n,1) for m in('sprint','rules','fcfs')},'problems where sprint is worse than rules',sum(r[1].get(('sprint',k),0)>r[1].get(('rules',k),0) for r in S))
