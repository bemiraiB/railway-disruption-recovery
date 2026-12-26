import json,time,urllib.request,urllib.parse,re,xml.etree.ElementTree as ET
P={}
log=[]
def get(u):
    for i in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'lit-search/1.0'}),timeout=40).read()
        except Exception as e:
            err=str(e); time.sleep(4+4*i)
    return None
def add(t,y,a,url,src,c=0):
    if not t: return
    k=re.sub(r'\W+','',t.lower())
    p=P.setdefault(k,dict(t=t,y=y,a=a or '',u=url,s=[]));p['s'].append(src)
    if a and not p['a']: p['a']=a
S2=['"train rescheduling"','"train dispatching"','"railway traffic management"','"train timetable rescheduling"','"multi-agent path finding"','"multi-agent pathfinding"','"multi agent path finding" delay','"railway disruption"','"train" "ejection chain"','"path relinking" train','"timetable rescheduling" heuristic','"flatland" railway','"job shop" "rescheduling" "right shift"','"blocking job shop" feasibility recovery','"plan repair" multi-robot fallback','"conflict resolution" train rerouting','"real-time railway"','"train rescheduling" "large neighborhood search"','"vehicle rescheduling problem"','"action dependency graph"','"aircraft recovery" "ejection chain"','"train platforming" recovery',"列车运行调整"]
for q in S2:
    tok='';n=0
    for pg in range(3):
        d=get('https://api.semanticscholar.org/graph/v1/paper/search/bulk?'+urllib.parse.urlencode(dict(query=q,fields='title,year,abstract,externalIds,url',year='1990-2027',sort='publicationDate:desc',**({'token':tok} if tok else {}))))
        if not d: log.append(('S2 FAIL',q));break
        d=json.loads(d);tot=d.get('total')
        for p in d.get('data') or []: add(p['title'],p['year'],p['abstract'],p['url'],'s2');n+=1
        tok=d.get('token')
        if not tok:break
        time.sleep(1.5)
    log.append((q,n,tot));time.sleep(1.5)
A=['all:"multi-agent path finding"','all:"multi-agent pathfinding"','all:"train rescheduling"','all:"train dispatching"','all:"railway" AND all:"rescheduling"','all:"railway" AND all:"disruption"','all:"flatland" AND all:"train"','all:"timetable" AND all:"delay" AND all:"train"','all:"multi-robot" AND all:"fallback"','all:"multi-robot" AND all:"replanning" AND all:"delay"']
ns={'a':'http://www.w3.org/2005/Atom'}
for q in A:
    n=0
    for st in range(0,2000,500):
        d=get('https://export.arxiv.org/api/query?'+urllib.parse.urlencode(dict(search_query=q,start=st,max_results=500,sortBy='submittedDate',sortOrder='descending')))
        if not d: log.append(('arxiv FAIL',q));break
        es=ET.fromstring(d).findall('a:entry',ns)
        for e in es: add(' '.join(e.find('a:title',ns).text.split()),int(e.find('a:published',ns).text[:4]),e.find('a:summary',ns).text,e.find('a:id',ns).text,'arxiv');n+=1
        time.sleep(3)
        if len(es)<500:break
    log.append((q,n))
json.dump(P,open('p.json','w'),ensure_ascii=False)
print(len(P));[print(l) for l in log]
