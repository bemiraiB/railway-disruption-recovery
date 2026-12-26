# Find long stretches (30-60 stations) where consecutive stations match in most trains, and rate them.
import json,collections,pickle
S=json.load(open('/tmp/w/dm/schedules.json'))
st={f['properties']['code']:(f['properties'],f['geometry'] and f['geometry']['coordinates']) for f in json.load(open('/tmp/w/dm/stations.json'))['features']}
by=collections.defaultdict(list)
for r in sorted(S,key=lambda r:r['id']): by[r['train_number']].append(r)
def sec(t): 
    if t in(None,'None'):return None
    h,m,s=map(int,t.split(':'));return h*3600+m*60+s
bad=back=0;tr={}
for t,v in by.items():
    o=[]
    for r in v:
        a,d=sec(r['arrival']),sec(r['departure'])
        if a is None and d is None: bad+=1;continue
        a=a if a is not None else d;d=d if d is not None else a
        o.append([r['station_code'],a,d])
    k=0;last=None
    for x in o:
        for j in(1,2):
            y=x[j]+k
            if last is not None and y<last:
                if last-y>43200:k+=86400;y+=86400
                else:back+=1
            x[j]=y;last=y
    tr[t]=o
print('rows without time',bad,'time goes back',back,'of',len(S))
pickle.dump((tr,st),open('/tmp/w/data/tt.pkl','wb'))
