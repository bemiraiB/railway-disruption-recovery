cd /tmp/w/dl3; F=/tmp/w/pf; X="chart=1 priority=config/india.priority"
H="order=0.3 switch=0.005 seconds=10"; M="method=mix first_mix_share=0.05 mix_share=0.4 $H"
SEEDS=2 CLASSES=$F/k python3 -I scripts/run_recovery_test.py $F/tst $F/r sprint="$M $X" today="$M" lns="method=lns $H $X" lns2="method=lns2 lns2_group=16 $H $X" push="method=push $H $X"
SEEDS=2 CLASSES=$F/k1 python3 -I scripts/run_recovery_test.py $F/tst $F/r sprintSF="$M $X"
echo ALLDONE
