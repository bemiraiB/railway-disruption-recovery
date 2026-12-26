import json,re,time,urllib.parse,sys
exec(open('h.py').read().split("S2=[")[0])
w=sys.argv[1]
if w=='ax':
  for q in ['abs:"MAPF"','abs:"agent path finding" AND abs:delays','abs:"train" AND abs:"dispatching" AND abs:"railway"','abs:"trains" AND abs:"conflicts" AND abs:"schedule"','abs:"multi-agent" AND abs:"collision-free" AND abs:"previous plan"','abs:"path finding" AND abs:repair','abs:"railway" AND abs:"heuristic"']:
    d=get('https://export.arxiv.org/api/query?'+urllib.parse.urlencode(dict(search_query=q,max_results=600,sortBy='submittedDate')))
    if not d: print('FAIL',q);continue
    ns={'a':'http://www.w3.org/2005/Atom'};es=ET.fromstring(d).findall('a:entry',ns);print(q,len(es))
    for e in es: add(' '.join(e.find('a:title',ns).text.split()),int(e.find('a:published',ns).text[:4]),e.find('a:summary',ns).text,e.find('a:id',ns).text,'arxiv')
    time.sleep(3)
elif w=='cite':
  for c in ['arXiv:2608.06702','arXiv:2511.09193','arXiv:2508.03777','DOI:10.1016/j.trb.2023.102786','arXiv:2601.04884','arXiv:2305.03574','arXiv:2306.06455','DOI:10.1609/aaai.v36i9.21266','DOI:10.1609/icaps.v31i1.15994','DOI:10.1016/j.trc.2025.105323']:
   for k in('citations','references') if '2608' in c or '3777' in c or '4884' in c else ('citations',):
    d=get(f'https://api.semanticscholar.org/graph/v1/paper/{c}/{k}?fields=title,year,abstract,url&limit=500')
    if not d: print('FAIL',c,k);continue
    x=json.loads(d).get('data') or [];print(c,k,len(x),flush=True)
    for r in x:
      p=r.get('citingPaper') or r.get('citedPaper');add(p['title'],p['year'],p['abstract'],p['url'],'cite')
else:
  for q in ['"train timetable rescheduling"','"multi-agent pathfinding"','"action dependency graph"','"temporal plan graph"','"MAPF" delays','"delay management" railway','"alternative graph" train','"lifelong multi-agent path finding"','"railway" "infeasible" repair heuristic','"train" "deadlock" dispatching','"job rescheduling" blocking train','"conflict-free" train rerouting recovery']:
    d=get('https://api.semanticscholar.org/graph/v1/paper/search/bulk?'+urllib.parse.urlencode(dict(query=q,fields='title,year,abstract,url',year='1990-2027')))
    if not d: print('FAIL',q);continue
    x=json.loads(d).get('data') or [];print(q,len(x),flush=True)
    for p in x:add(p['title'],p['year'],p['abstract'],p['url'],'s2')
    json.dump(P,open(f'p_{w}.json','w'))
json.dump(P,open(f'p_{w}.json','w'))
