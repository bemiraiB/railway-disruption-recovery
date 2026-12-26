"""Checks every plan with DISPLIB's displib_verify.py. Usage: verify.py RUN_DIR CORE ... writes RUN_DIR/checked.json"""
import sys,json,glob,os,re,importlib.util
from concurrent.futures import ProcessPoolExecutor
spec=importlib.util.spec_from_file_location('v','/tmp/w/ver/displib_verify.py');v=importlib.util.module_from_spec(spec);sys.modules['v']=v;spec.loader.exec_module(v)
P={os.path.basename(p)[:-5]:p for p in glob.glob('/tmp/w/prob/**/*.json',recursive=True)}
def one(args):
    case,files=args; prob=v.parse_problem(json.load(open(P[case]))); out={}
    for f in files:
        try: out[os.path.basename(f)[:-5]]=int(v.verify_solution(prob,v.parse_solution(json.load(open(f)))))
        except Exception as e: out[os.path.basename(f)[:-5]]=f'INVALID {e}'
    return out
if __name__=='__main__':
    d=sys.argv[1]; dst=f'{d}/checked.json'; done=json.load(open(dst)) if os.path.exists(dst) else {}
    todo={}
    for line in open(f'{d}/runs.jsonl'):
        r=json.loads(line); n=f"{r['case']}.{r['limit']}.{r['seed']}"
        if 'score' in r and n not in done: todo.setdefault(r['case'],[]).append(f'{d}/{n}.json')
    with ProcessPoolExecutor(int(sys.argv[2])) as ex:
        for o in ex.map(one,todo.items()): done.update(o)
    json.dump(done,open(dst,'w'))
    print(len(done),'checked, invalid',sum(isinstance(x,str) for x in done.values()))
