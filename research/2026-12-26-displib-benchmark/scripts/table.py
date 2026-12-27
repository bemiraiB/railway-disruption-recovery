import json,csv,re,statistics as st
from math import inf,log,exp
best=json.load(open('/tmp/w/best.json')); R={}; bad=0; slow=0
for d in ('run','runm'):
    ck=json.load(open(f'/tmp/w/{d}/checked.json'))
    for l in open(f'/tmp/w/{d}/runs.jsonl'):
        r=json.loads(l); k=f"{r['case']}.{r['limit']}.{r['seed']}"
        if 'score' in r and k not in ck: continue
        ok='score' in r and ck[k]==r['score']; bad+='score' in r and not ok
        slow=max(slow,r.get('seconds',0)-r['limit'])
        R.setdefault((r['case'],r['limit']),[]).append(r['score'] if ok else inf)
def group(n):
    return re.sub(r'_\d+$','',n)
order=['smi_close','smi_headway','swi','nor1_critical','nor1_full','nor2','nor3','nor4_small','nor4_large','nor5_small','nor5_large','wab_small','wab_large']
rows=[]
for n in sorted(best,key=lambda n:(order.index(group(n)),int(n.split('_')[-1]))):
    b=best[n]; row={'case':n,'best_known':b['best'],'source':b['source'],'proven_best':b['proven'],'displib_list':b['DISPLIB list']}
    for s in (10,60):
        v=sorted(R.get((n,s),[])); row[f'runs_{s}']=len(v)
        if not v: continue
        m=st.median_low(v) if len(v)%2 else st.median(v)
        row[f'median_{s}'],row[f'best_{s}'],row[f'worst_{s}']=m,v[0],v[-1]
        row[f'failed_{s}']=sum(x==inf for x in v)
        row[f'result_{s}']='win' if m<b['best'] else 'tie' if m==b['best'] else 'lose' if m<inf else 'no plan'
        row[f'gap_{s}']=round(100*(m-b['best'])/b['best'],2) if b['best'] and m<inf else None
    rows.append(row)
keys=list(dict.fromkeys(k for r in rows for k in r))
with open('/tmp/w/table.csv','w') as f: w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)
print('bad',bad,'over time',round(slow,3))
for s in (10,60):
    print(f'== {s} s'); T=[0]*4
    for g in order+['ALL']:
        q=[r for r in rows if (g=='ALL' or group(r['case'])==g) and f'result_{s}' in r]
        if not q: continue
        c=[sum(r[f'result_{s}']==x for r in q) for x in ('win','tie','lose','no plan')]
        gp=[r[f'gap_{s}'] for r in q if r[f'gap_{s}'] is not None]
        bb=[sum(r[f'best_{s}']<r['best_known'] for r in q),sum(r[f'best_{s}']==r['best_known'] for r in q)]
        within=sum(x<=1 for x in gp)
        print(f"{g:14} n{len(q):3} win/tie/lose/none {c} gap mean {st.mean(gp) if gp else 0:6.2f} median {st.median(gp) if gp else 0:6.2f} max {max(gp,default=0):6.2f} within1% {within} | best-of-runs win/tie {bb} failed {sum(r[f'failed_{s}'] for r in q)} vsList win {sum(r[f'median_{s}']<r['displib_list'] for r in q)}")
