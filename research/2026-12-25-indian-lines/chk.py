import pickle,json,collections,math,sqlite3
tr,st=pickle.load(open('/tmp/w/data/tt.pkl','rb'))
print(json.load(open('/tmp/w/dm/trains.json'))['features'][5]['properties'])
L=[('MGS','NYN',61.28),('ALD','CNB',59),('TDL','PNK',77),('IGP','MMR',0),('ET','AMLA',0),('KGP','BHC',0),('KUR','BAM',0),('WADI','RC',0),('DHO','JHS',0),('JHS','BINA',0),('GKP','CPR',0),('BTE','BKI',10.43),('BXN','IDH',5.71),('AWR','MTJ',4.71),('DKJ','YP',0),('NGP','TMR',0),('PWL','MTJ',65),('AGC','DHO',47.4)]
def hav(a,b):
    p=math.pi/180;x=math.sin((b[1]-a[1])*p/2)**2+math.cos(a[1]*p)*math.cos(b[1]*p)*math.sin((b[0]-a[0])*p/2)**2
    return 12742*math.asin(math.sqrt(x))
c=sqlite3.connect('file:/tmp/w/src/railpulse/railpulse-main/data/train_eta.db?mode=ro',uri=True)
new={'MGS':'DDU','ALD':'PRYJ','JHS':'VGLJ'}
for a,b,off in L:
    seqs=collections.Counter();d=[0,0];cat=collections.Counter()
    for t,o in tr.items():
        c2=[x[0] for x in o]
        if a in c2 and b in c2:
            i,j=c2.index(a),c2.index(b);k=0 if i<j else 1;d[k]+=1
            s=c2[min(i,j):max(i,j)+1];s=s if k==0 else s[::-1];seqs[tuple(s)]+=1
            cat[t[0]]+=1
    if not seqs: print(a,b,'none');continue
    s,n=max(seqs.items(),key=lambda z:(z[1]*len(z[0])))
    miss=[x for x in s if not st.get(x,(0,None))[1]]
    P=[st[x][1] for x in s if st.get(x,(0,None))[1]]
    h=[hav(p,q) for p,q in zip(P,P[1:])]
    dl=[]
    for x in s:
        q=c.execute("select count(*),count(distinct train_no) from delays where station=?",(new.get(x,x),)).fetchone()
        if q[0]:dl.append((x,q))
    print(a,b,'official',off,'trains',d,dict(cat),'stations',len(s),'same list',n,'variants',len(seqs),'miss',miss,'km',round(sum(h)),'maxhop',round(max(h),1),dl[:6])
