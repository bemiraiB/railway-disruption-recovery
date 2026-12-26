import json,sys,collections
for d in sys.argv[1:]:
    t=collections.defaultdict(lambda:collections.defaultdict(list));f={};fl={};g=collections.defaultdict(list)
    for r in map(json.loads,open(d+'/runs.jsonl')):
        if 'error' in r: print(r);continue
        t[r['case']][r['method']].append(r['score']);f[r['case']]=r['first'];fl[r['case']]=r['floor']
        if r['method']=='lns2':g[r['case']].append(r['collisions'][1])
    print(d)
    for c in sorted(t): print(f"{c:22} first {f[c]:>8} floor {fl[c]:>8}",{m:round(sum(v)/len(v)) for m,v in sorted(t[c].items())},'lns2 clashes left',g[c])
