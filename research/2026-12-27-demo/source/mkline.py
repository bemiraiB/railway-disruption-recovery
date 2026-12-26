import json,math,sys
S={f['properties']['code']:f for f in json.load(open('dm/stations.json'))['features']}
def km(a,b):
    p=math.pi/180;x=math.sin((b[1]-a[1])*p/2)**2+math.cos(a[1]*p)*math.cos(b[1]*p)*math.sin((b[0]-a[0])*p/2)**2
    return 12742*math.asin(math.sqrt(x))*1.02
for n in sys.argv[1:]:
    c=json.load(open(f'il/lines/{n}.json'));i=json.load(open(f'il/lines/{n}.info'));p=json.load(open(f'il/timetable/{n}.plan'))
    codes=[r[0] for r in json.load(open('il/lines/tracks.json'))[n]]
    k=[int(l.split()[0]) for l in open(f'prob/k/{n}_71.txt')]
    d=0;st=[]
    for a in codes:
        g=S[a]['geometry']['coordinates']
        if st: d+=km(prev,g)
        prev=g;st.append([a,S[a]['properties']['name'],round(d,1)])
    tr={};T=[]
    plan=[[] for _ in c['trains']]
    for e in p['events']:plan[e['train']].append([e['time'],e['operation']])
    for q,(ops,f) in enumerate(zip(c['trains'],i['trains'])):
        O=[]
        for o in ops:
            r=o.get('resources',[]);assert len(r)<2 and not any(x.get('release_time') for x in r)
            O.append([o.get('start_lb',0),o['min_duration'],tr.setdefault(r[0]['resource'],len(tr)) if r else -1,*o['successors']])
        v=[(o,t) for t,o in sorted(plan[q])]
        T.append({'no':f['number'],'dir':f['direction'],'cls':k[q],'ops':O,'plan':v})
    json.dump({'id':n,'stations':st,'tracks':list(tr),'trains':T},open(f'site/{n}.json','w'),separators=(',',':'))
    print(n,[s[1:] for s in st])
