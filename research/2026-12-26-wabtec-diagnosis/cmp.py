import csv,json,math,random,re,statistics as st
from collections import defaultdict
random.seed(1)
def comp(D,a,b,clusters=None):
    """typical change of a against b: mean over places of mean log ratio, 95% bootstrap"""
    P=defaultdict(list)
    for (c,m) in list(D):
        if m==a and (c,b) in D and st.mean(D[c,b])>0: P[clusters(c) if clusters else c].append(math.log(max(st.mean(D[c,a]),1)/st.mean(D[c,b])))
    v=[st.mean(x) for x in P.values()]
    if not v: return 'none'
    B=sorted(st.mean(random.choices(v,k=len(v))) for _ in range(5000));f=lambda x:100*(math.exp(x)-1)
    return f'{f(st.mean(v)):+6.1f}% ({f(B[125]):+.1f} to {f(B[4874]):+.1f}), lower on {sum(x<-1e-9 for x in v)}/{len(v)}'
if __name__=='__main__':
    D=defaultdict(list);seen=[]
    for r in csv.DictReader(open('/tmp/w/simout/runs.csv')):
        D[r['trains'],r['map_seed']] if 0 else D[(r['trains'],r['map_seed']),r['method']].append(float(r['late']))
        seen.append((r['plan_error'],float(r['wall_seconds'])))
    print('sim runs',len(seen),'errors',sum(bool(e) for e,_ in seen),'longest',max(w for _,w in seen))
    for t in('200','400'):
        E={k:v for k,v in D.items() if k[0][0]==t}
        print(t,{m:round(st.mean(st.mean(v) for k,v in E.items() if k[1]==m)) for m in('sprint','dec23')},'dec23 vs sprint',comp(E,'dec23','sprint'))
