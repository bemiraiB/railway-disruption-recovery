"""Runs solver on cases; jobs are claimed with lock files so several instances can share a folder.
Usage: bench.py SOLVER CASES_DIR OUT_DIR CORES(0,1) FIXED_OPTIONS  JOBS: seconds:seeds,..."""
import json,os,pathlib,random,subprocess,sys,threading
solver,folder,out,cores,opts,plan=sys.argv[1:7]
folder,out=pathlib.Path(folder),pathlib.Path(out);(out/'claim').mkdir(parents=True,exist_ok=True)
jobs=[(c.stem,int(t.split(':')[0]),s) for t in plan.split(',') for c in sorted(folder.glob('*.txt')) for s in range(int(t.split(':')[1]))]
random.Random(1).shuffle(jobs); lock=threading.Lock()
def work(core):
    for case,sec,seed in jobs:
        n=f'{case}.{sec}.{seed}'
        try: os.close(os.open(out/'claim'/n,os.O_CREAT|os.O_EXCL))
        except FileExistsError: continue
        r=subprocess.run(['taskset','-c',str(core),solver,f'{folder}/{case}.txt',f'{out}/{n}.json',f'seed={seed}',f'seconds={sec}',*opts.split()],capture_output=True,text=True)
        row={'case':case,'limit':sec,'seed':seed,**(json.loads(r.stdout) if r.stdout else {'error':r.stderr or f'code {r.returncode}'})}
        with lock,open(out/'runs.jsonl','a') as f: f.write(json.dumps(row)+'\n')
T=[threading.Thread(target=work,args=(c,)) for c in cores.split(',')]
[t.start() for t in T];[t.join() for t in T];print('done')
