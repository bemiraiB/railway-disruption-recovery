# Greedy: from each busy ordered pair, extend while most trains continue to the same next station.
import pickle,collections
tr,st=pickle.load(open('/tmp/w/data/tt.pkl','rb'))
nx=collections.defaultdict(collections.Counter)
for o in tr.values():
    for a,b in zip(o,o[1:]): nx[a[0]][b[0]]+=1
und=collections.Counter()
for a in nx:
    for b,n in nx[a].items(): und[frozenset((a,b))]+=n
used=set();res=[]
for e,n in und.most_common():
    if e in used or n<30: continue
    p=list(e)
    for side in(0,1):
        while len(p)<70:
            x=p[-1];c=[(und[frozenset((x,y))],y) for y in set(nx[x])|{a for a in nx if x in nx[a]} if y not in p]
            c=[z for z in c if z[0]>=.6*n and z[0]>=30]
            if not c:break
            p.append(max(c)[1])
        p.reverse()
    for a,b in zip(p,p[1:]): used.add(frozenset((a,b)))
    if len(p)>=20: res.append((len(p),n,min(und[frozenset(z)] for z in zip(p,p[1:])),p))
res.sort(key=lambda r:-r[2]*r[0])
for l,n,m,p in res[:45]: print(l,n,m,p[0],p[l//4],p[l//2],p[3*l//4],p[-1])
