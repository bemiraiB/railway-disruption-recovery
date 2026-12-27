"""Final evaluation of train priority, by pass-rule.md. Run from the folder with j k k1 p r."""
import sys,json,glob,os,collections,math,random;sys.path.insert(0,'/tmp/w/scripts')
from check import check
from multiprocessing import Pool
W={1:16,2:8,3:4,4:1};Y={1:12,2:6,3:4,4:3};N={1:'Rajdhani, Shatabdi, Duronto',2:'superfast, mail, express',3:'passenger, MEMU',4:'goods'}
M=['sprint','today','lns','lns2','push','sprintSF'];P={'rules':'b','rules2':'a','fcfs':'c','rulesSF':'s'}
def one(c):
    J=json.load(open(f'j/{c}.json'));o={};bad=[]
    due=[(x['train'],x['operation'],x['threshold']) for x in J['objective']]
    K={d:[int(l.split()[0]) for l in open(f'{d}/{c}.txt')] for d in('k','k1')}
    for m in [*M,*P]:
        k=K['k1' if m.endswith('SF') else 'k'];w={x:1 for x in W} if m=='today' else W
        fs=[f'r/{c}.{m}.{s}.json' for s in(0,1)] if m in M else [f'p/{c}.{P[m]}.json']
        for x in J['objective']:x['coeff']=w[k[x['train']]]
        late=[0]*len(k)
        for f in fs:
            p=json.load(open(f));e=check(J,p)
            if e:bad.append((f,e))
            t={(q['train'],q['operation']):q['time'] for q in p['events']}
            for n,q,d in due:late[n]+=max(0,t[n,q]-d)/60/len(fs)
        o[m]=(k,late)
    return c,o,bad
if __name__=='__main__':
    R=Pool(4).map(one,sorted(os.path.basename(f)[:-5] for f in glob.glob('j/*.json')))
    runs=[json.loads(l) for l in open('r/runs.jsonl')]
    print(len(R),'problems,',len(runs),'runs, errors',sum('error' in r for r in runs),', bad plans',sum(len(r[2]) for r in R),[b for r in R for b in r[2]][:3])
    print('longest run',{m:max(r['seconds'] for r in runs if r['method']==m) for m in M})
    rng=random.Random(1);pc=lambda x:100*(math.exp(x)-1)
    place=lambda c:c.rsplit('_',1)[0].split('_net')[0]
    def boot(v,f):
        b=sorted(f([rng.choice(v) for _ in v]) for _ in range(10000));return b[250],b[9749]
    for g,name in((0,'LINES'),(1,'NETWORKS')):
        S=[r for r in R if ('_net' in r[0])==g];print(f'\n{name}: {len(S)} problems')
        wt=lambda r,m,w:max(1/60,sum(w[k]*l for k,l in zip(*r[1][m])))
        def ratio(a,b,w,txt):
            L=collections.defaultdict(list)
            for r in S:L[place(r[0])].append(math.log(wt(r,a,w)/wt(r,b,w)))
            v=[sum(x)/len(x) for x in L.values()];lo,hi=boot(v,lambda z:sum(z)/len(z));print(f'  {a} vs {b:8} {txt}: {pc(sum(v)/len(v)):6.1f}% ({pc(lo):.1f} to {pc(hi):.1f}), better on {sum(x<0 for x in v)}/{len(v)} places; by minutes {100*(sum(wt(r,a,w) for r in S)/sum(wt(r,b,w) for r in S)-1):.1f}%')
        for b in('rules','fcfs','rules2','today','lns','lns2','push'):ratio('sprint',b,W,'weights 16,8,4,1')
        for b in('rules','fcfs','rules2','today'):ratio('sprint',b,Y,'weights 1,1/2,1/3,1/4')
        for b in('rules','today'):ratio('sprint',b,{x:1 for x in W},'equal weights')
        ratio('sprintSF','rulesSF',W,'superfast in class 1')
        for title,ms,key in(('',['sprint','rules','rules2','fcfs','today','lns','lns2','push'],'sprint'),('superfast in class 1:',['sprintSF','rulesSF'],'sprintSF')):
            if title:print(' ',title)
            for x in N:
                n=sum(k==x for r in S for k in r[1][key][0])
                if not n:continue
                av=lambda T,m:sum(l for r in T for k,l in zip(*r[1][m]) if k==x)
                print(f"  {N[x]:28}{n:5} trains, minutes late:",{m:round(av(S,m)/n,1) for m in ms})
                G=collections.defaultdict(list)
                for r in S:G[place(r[0])].append(r)
                for b in ms[1:3] if key=='sprint' else ms[1:]:
                    f=lambda gs:av([r for q in gs for r in q],key)/max(1e-9,av([r for q in gs for r in q],b))-1
                    lo,hi=boot(list(G.values()),f);print(f'      vs {b:8} {100*f(list(G.values())):6.1f}% ({100*lo:.1f} to {100*hi:.1f})')
        for lim in(15,3):
            print(f'  passenger-carrying trains more than {lim} min late, %:',{m:round(100*sum(l>lim for r in S for k,l in zip(*r[1][m]) if k<4)/sum(k<4 for r in S for k in r[1][m][0]),1) for m in('sprint','rules','rules2','fcfs','today')})
