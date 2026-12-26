import json,collections,sqlite3
S=json.load(open('/tmp/w/dm/schedules.json'));T=json.load(open('/tmp/w/dm/trains.json'))
print(len(S),len(T['features']))
by=collections.defaultdict(list)
for r in S: by[r['train_number']].append(r)
for v in by.values(): v.sort(key=lambda r:r['id'])
n=collections.Counter(r['station_code'] for r in S)
print(len(by),n.most_common(15))
# candidate corridors: trains through each consecutive pair (dense listing includes passing stations?)
pair=collections.Counter()
for v in by.values():
    for a,b in zip(v,v[1:]): pair[a['station_code'],b['station_code']]+=1
print(pair.most_common(40))
for t in ('12951','12301','12859','58001'):
    print(t,[(r['station_code'],r['arrival'],r['departure'],r['day']) for r in by.get(t,[])][:40])
c=sqlite3.connect('file:/tmp/w/src/railpulse/railpulse-main/data/train_eta.db?mode=ro',uri=True)
q=collections.Counter(s for s,in c.execute('select station from schedule'));print(q.most_common(40))
