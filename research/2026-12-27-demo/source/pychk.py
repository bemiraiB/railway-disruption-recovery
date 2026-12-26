import json,glob,sys
sys.path.insert(0,'/mnt/project-files/research/sprint-rail')
from check import check
n=bad=0
for f in glob.glob('chk/*.out'):
    c=json.load(open('chk/'+f.split('/')[1].split('.')[0]+'.case.json'));p=json.load(open(f))
    # check.py scores all trains alike, so give it that total
    t={(e['train'],e['operation']):e['time'] for e in p['events']}
    p['objective_value']=sum(max(0,t[o['train'],o['operation']]-o['threshold']) for o in c['objective'])
    m=check(c,p);n+=1
    if m:bad+=1;print(f,m)
print(n,'plans',bad,'bad')
