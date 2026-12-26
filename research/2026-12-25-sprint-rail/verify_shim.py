import json,sys,os
sys.path.insert(0,'/tmp/w/scripts');from check import check
c,p=(json.load(open(x)) for x in sys.argv[1:3]);m=check(c,p)
print(m or f"solution is feasible\nobjective value {p['objective_value']}.")
