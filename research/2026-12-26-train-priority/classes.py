"""Facts a controller needs per train. Usage: classes.py BASE.json BASE.info CASE.json OUT.txt
OUT, one line per train: class, 1 if broken down, seconds late on entry. OUT.single: numbers of the single-line sections.
Classes by the official order (South Central Railway Operating Manual 2023, p. 61): 1 Rajdhani, Shatabdi, Duronto;
2 superfast, mail, express; 3 passenger, MEMU, DEMU; 4 goods. SUPERFAST=1 in the environment puts superfast trains in class 1."""
import json,sys,os
ty={f['properties']['number']:f['properties']['type'] for f in json.load(open('/tmp/w/dm/trains.json'))['features']}
C={'Raj':1,'Shtb':1,'Drnt':1,'Pass':3,'MEMU':3,'DEMU':3}
if os.environ.get('SUPERFAST'):C['SF']=1
b,i,c=(json.load(open(x)) for x in sys.argv[1:4]);tr={};o=[]
for t in c['trains']:
    for q in t:
        for r in q.get('resources',[]):tr.setdefault(r['resource'],len(tr))
for a,t,n in zip(b['trains'],i['trains'],c['trains']):
    k=4 if t['goods'] else C.get(ty.get(t['number']) or ty.get(t['number'][:5]) or '',2)
    broken=any(x['min_duration']!=y['min_duration'] for x,y in zip(a,n));f=a[0]['successors'][0]
    o.append(f"{k} {int(broken)} {max(0,n[f]['start_lb']-a[f]['start_lb'])}\n")
open(sys.argv[4],'w').write(''.join(o))
open(sys.argv[4]+'.single','w').write('\n'.join(str(n) for r,n in tr.items() if '-' in r and r.count('.')==1)+'\n')
