cd /tmp/w/dl2
M="method=mix first_mix_share=0.05 mix_share=0.4"; L="method=lns"; T="method=lns2 lns2_group=16"; P="method=push"; H="order=0.3 switch=0.005 seconds=10"; Z="order=0 seconds=10"
SEEDS=2 python3 -I scripts/run_recovery_test.py /tmp/w/fin/tst /tmp/w/fin/r sprint="$M $H" old_sprint="$M $Z" lns="$L $Z" lns2="$T $Z" push="$P $Z" lns_h="$L $H" lns2_h="$T $H" push_h="$P $H"
