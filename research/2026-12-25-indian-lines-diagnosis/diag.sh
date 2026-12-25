cd /tmp/w/dl
O="order=0.6 seconds=10"
SEEDS=1 python3 -I scripts/run_recovery_test.py /tmp/w/tst /tmp/w/d10 mixpush="method=mix order=0 first_mix_share=0.05 mix_share=0.4 repeat=push draw_late=0 seconds=10" pushO="method=push $O" mixO="method=mix first_mix_share=0.05 mix_share=0.4 $O" lnsO="method=lns $O"
SEEDS=1 python3 -I scripts/run_recovery_test.py /tmp/w/hard /tmp/w/dh mix="method=mix order=0 first_mix_share=0.05 mix_share=0.4 seconds=10" lns="method=lns order=0 seconds=10" lns2="method=lns2 lns2_group=16 order=0 seconds=10" push="method=push order=0 seconds=10"
SEEDS=1 python3 -I scripts/run_recovery_test.py /tmp/w/tst /tmp/w/d60 pushO="method=push order=0.6 seconds=60"
echo ALLDONE
