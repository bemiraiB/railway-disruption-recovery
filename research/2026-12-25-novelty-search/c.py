import sys,json;exec(open('h.py').read().split("S2=[")[0])
c=sys.argv[1]
d=get(f'https://api.semanticscholar.org/graph/v1/paper/{c}/citations?fields=title,year,abstract,url&limit=300')
o=[x['citingPaper'] for x in json.loads(d)['data']] if d else None
json.dump(o,open('c_'+c.split('/')[-1].replace(':','_')+'.json','w'))
