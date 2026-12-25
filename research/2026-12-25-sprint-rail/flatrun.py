import sys,pathlib
from rail_recovery.experiments.recovery.config import load_recovery_check
from rail_recovery.experiments.recovery.runner import run_all
if __name__=='__main__': run_all(load_recovery_check(sys.argv[1]),pathlib.Path(sys.argv[2]),cpus=[0,1,2,3])
