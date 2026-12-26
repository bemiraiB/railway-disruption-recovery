"""Class and breakdown of every train. Usage: classes.py BASE_CASE.json BASE.info CASE.json OUT.txt
Classes by the published order: 1 Rajdhani, Shatabdi, Duronto; 2 superfast, mail, express; 3 passenger, MEMU, DEMU; 4 goods."""
import json,sys
ty={f['properties']['number']:f['properties']['type'] for f in json.load(open('/tmp/w/dm/trains.json'))['features']}
C={'Raj':1,'Shtb':1,'Drnt':1,'Pass':3,'MEMU':3,'DEMU':3}
def classes(base,info,case):
    o=[]
    for a,t,b in zip(base['trains'],info,case['trains']):
        n=t['number'];k=4 if t['goods'] else C.get(ty.get(n) or ty.get(n[:5]) or '',2)
        o.append((k,int(any(x['min_duration']!=y['min_duration'] for x,y in zip(a,b)))))
    return o
if __name__=='__main__':
    b,i,c=(json.load(open(x)) for x in sys.argv[1:4]);open(sys.argv[4],'w').write(''.join(f'{x} {y}\n' for x,y in classes(b,i['trains'],c)))
