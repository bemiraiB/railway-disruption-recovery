import csv,collections
R=list(csv.DictReader(open('/mnt/project-files/research/safe-mix/runs.csv')))
print({r['method'] for r in R})
g=collections.defaultdict(list)
for r in R:
    if r['budget']=='10.0':g[r['trains'],r['breakdown'],r['method']].append(r)
f=lambda v,k:round(sum(float(x[k] or 0) for x in v)/len(v),2)
for k,v in sorted(g.items()):print(k,len(v),{c:f(v,c) for c in('running','late','safe_plan_delay','method_delay','final_delay','method_seconds','clashes_at_start','clashes_at_end','iterations')})
