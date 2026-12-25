import sys,json,pathlib;sys.path.insert(0,'/tmp/w/scripts')
import network
o=pathlib.Path('/tmp/w/fin/ncases')
for s in('net2','net3'):
    for n in network.NETS:
        c,i,st=network.build(n,.93,50.0,s);(o/f'{n}_{s}.json').write_text(json.dumps(c));(o/f'{n}_{s}.info').write_text(json.dumps({'trains':i,**st}));print(n,s,len(c['trains']))
