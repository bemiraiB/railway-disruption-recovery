# Order + size headroom: FAIL

## gain

| trains | budget_s | scenarios | fixed_size_per_half | mean_gain | ci_low | ci_high | p_one_sided | gain_of_totals |
|---|---|---|---|---|---|---|---|---|
| 200 | 5 | 10 | random/8/shortest_route_first/4 | 0.0016 | -0.0376 | 0.0329 | 0.4428 | 0.0125 |
| 200 | 15 | 10 | random/8/random/8 | -0.0223 | -0.0351 | -0.0086 | 0.9992 | -0.0196 |
| 200 | 30 | 10 | random/8/random/8 | 0.0010 | -0.0096 | 0.0127 | 0.4602 | 0.0036 |
| 400 | 5 | 10 | random/4/longest_route_first/4 | -0.0036 | -0.0111 | 0.0029 | 0.8420 | -0.0031 |
| 400 | 15 | 10 | random/4/random/4 | -0.0133 | -0.0271 | 0.0048 | 0.9296 | -0.0084 |
| 400 | 30 | 10 | shortest_route_first/8/shortest_route_first/8 | -0.0120 | -0.0408 | 0.0118 | 0.8145 | -0.0122 |

## verdict

| trains | min_gain_15_30 | min_ci_low_15_30 | p_max | holm_significant | passes |
|---|---|---|---|---|---|
| 200 | -0.0223 | -0.0351 | 0.9992 | False | False |
| 400 | -0.0133 | -0.0408 | 0.9296 | False | False |

## wins

| trains | budget_s | group_size | win_share_runs | win_share_scenarios |
|---|---|---|---|---|
| 200 | 5 | longest_route_first/16 | 0.0250 | 0.0000 |
| 200 | 5 | longest_route_first/4 | 0.1000 | 0.1000 |
| 200 | 5 | longest_route_first/8 | 0.0500 | 0.0000 |
| 200 | 5 | most_delayed_first/16 | 0.0250 | 0.0000 |
| 200 | 5 | most_delayed_first/4 | 0.0750 | 0.0000 |
| 200 | 5 | most_delayed_first/8 | 0.0250 | 0.2000 |
| 200 | 5 | random/16 | 0.0000 | 0.0000 |
| 200 | 5 | random/4 | 0.1250 | 0.1000 |
| 200 | 5 | random/8 | 0.2000 | 0.2000 |
| 200 | 5 | shortest_route_first/16 | 0.0500 | 0.0000 |
| 200 | 5 | shortest_route_first/4 | 0.1500 | 0.2000 |
| 200 | 5 | shortest_route_first/8 | 0.1750 | 0.2000 |
| 200 | 15 | longest_route_first/16 | 0.1000 | 0.1000 |
| 200 | 15 | longest_route_first/4 | 0.0000 | 0.0000 |
| 200 | 15 | longest_route_first/8 | 0.1250 | 0.0000 |
| 200 | 15 | most_delayed_first/16 | 0.0500 | 0.1000 |
| 200 | 15 | most_delayed_first/4 | 0.0250 | 0.0000 |
| 200 | 15 | most_delayed_first/8 | 0.1000 | 0.2000 |
| 200 | 15 | random/16 | 0.1500 | 0.0000 |
| 200 | 15 | random/4 | 0.0500 | 0.0000 |
| 200 | 15 | random/8 | 0.2000 | 0.4000 |
| 200 | 15 | shortest_route_first/16 | 0.0750 | 0.2000 |
| 200 | 15 | shortest_route_first/4 | 0.0500 | 0.0000 |
| 200 | 15 | shortest_route_first/8 | 0.0750 | 0.0000 |
| 200 | 30 | longest_route_first/16 | 0.0500 | 0.0000 |
| 200 | 30 | longest_route_first/4 | 0.0000 | 0.0000 |
| 200 | 30 | longest_route_first/8 | 0.0250 | 0.0000 |
| 200 | 30 | most_delayed_first/16 | 0.0500 | 0.1000 |
| 200 | 30 | most_delayed_first/4 | 0.0250 | 0.0000 |
| 200 | 30 | most_delayed_first/8 | 0.1375 | 0.1000 |
| 200 | 30 | random/16 | 0.2750 | 0.3000 |
| 200 | 30 | random/4 | 0.0250 | 0.0000 |
| 200 | 30 | random/8 | 0.2625 | 0.4000 |
| 200 | 30 | shortest_route_first/16 | 0.1000 | 0.1000 |
| 200 | 30 | shortest_route_first/4 | 0.0000 | 0.0000 |
| 200 | 30 | shortest_route_first/8 | 0.0500 | 0.0000 |
| 400 | 5 | longest_route_first/16 | 0.0250 | 0.0000 |
| 400 | 5 | longest_route_first/4 | 0.2250 | 0.3000 |
| 400 | 5 | longest_route_first/8 | 0.1000 | 0.1000 |
| 400 | 5 | most_delayed_first/16 | 0.0000 | 0.0000 |
| 400 | 5 | most_delayed_first/4 | 0.1250 | 0.0000 |
| 400 | 5 | most_delayed_first/8 | 0.0500 | 0.1000 |
| 400 | 5 | random/16 | 0.0000 | 0.0000 |
| 400 | 5 | random/4 | 0.1750 | 0.1000 |
| 400 | 5 | random/8 | 0.0250 | 0.0000 |
| 400 | 5 | shortest_route_first/16 | 0.0500 | 0.0000 |
| 400 | 5 | shortest_route_first/4 | 0.1250 | 0.2000 |
| 400 | 5 | shortest_route_first/8 | 0.1000 | 0.2000 |
| 400 | 15 | longest_route_first/16 | 0.0250 | 0.0000 |
| 400 | 15 | longest_route_first/4 | 0.0750 | 0.3000 |
| 400 | 15 | longest_route_first/8 | 0.1250 | 0.0000 |
| 400 | 15 | most_delayed_first/16 | 0.0000 | 0.0000 |
| 400 | 15 | most_delayed_first/4 | 0.1250 | 0.0000 |
| 400 | 15 | most_delayed_first/8 | 0.0750 | 0.0000 |
| 400 | 15 | random/16 | 0.0250 | 0.0000 |
| 400 | 15 | random/4 | 0.2000 | 0.3000 |
| 400 | 15 | random/8 | 0.1000 | 0.1000 |
| 400 | 15 | shortest_route_first/16 | 0.0250 | 0.0000 |
| 400 | 15 | shortest_route_first/4 | 0.0250 | 0.1000 |
| 400 | 15 | shortest_route_first/8 | 0.2000 | 0.2000 |
| 400 | 30 | longest_route_first/16 | 0.0875 | 0.0000 |
| 400 | 30 | longest_route_first/4 | 0.0250 | 0.0000 |
| 400 | 30 | longest_route_first/8 | 0.1125 | 0.1000 |
| 400 | 30 | most_delayed_first/16 | 0.0000 | 0.0000 |
| 400 | 30 | most_delayed_first/4 | 0.0500 | 0.0000 |
| 400 | 30 | most_delayed_first/8 | 0.0750 | 0.0000 |
| 400 | 30 | random/16 | 0.1000 | 0.1000 |
| 400 | 30 | random/4 | 0.1250 | 0.3000 |
| 400 | 30 | random/8 | 0.1000 | 0.2000 |
| 400 | 30 | shortest_route_first/16 | 0.0250 | 0.0000 |
| 400 | 30 | shortest_route_first/4 | 0.0500 | 0.0000 |
| 400 | 30 | shortest_route_first/8 | 0.2500 | 0.3000 |

## mean_delay

| trains | budget_s | group_size | mean_delay | share_of_initial_left |
|---|---|---|---|---|
| 200 | 5 | longest_route_first/16 | 7586.2000 | 0.7684 |
| 200 | 5 | longest_route_first/4 | 7147.0250 | 0.7265 |
| 200 | 5 | longest_route_first/8 | 7208.6000 | 0.7297 |
| 200 | 5 | most_delayed_first/16 | 7855.4750 | 0.7970 |
| 200 | 5 | most_delayed_first/4 | 7208.5250 | 0.7324 |
| 200 | 5 | most_delayed_first/8 | 7325.0500 | 0.7411 |
| 200 | 5 | random/16 | 7737.9000 | 0.7845 |
| 200 | 5 | random/4 | 7101.7750 | 0.7212 |
| 200 | 5 | random/8 | 7113.7500 | 0.7210 |
| 200 | 5 | shortest_route_first/16 | 7474.2750 | 0.7601 |
| 200 | 5 | shortest_route_first/4 | 7108.2000 | 0.7230 |
| 200 | 5 | shortest_route_first/8 | 7089.8250 | 0.7193 |
| 200 | 15 | longest_route_first/16 | 6682.2750 | 0.6764 |
| 200 | 15 | longest_route_first/4 | 6762.9750 | 0.6867 |
| 200 | 15 | longest_route_first/8 | 6527.0750 | 0.6610 |
| 200 | 15 | most_delayed_first/16 | 6829.8750 | 0.6918 |
| 200 | 15 | most_delayed_first/4 | 6714.5250 | 0.6804 |
| 200 | 15 | most_delayed_first/8 | 6483.9500 | 0.6567 |
| 200 | 15 | random/16 | 6568.9750 | 0.6658 |
| 200 | 15 | random/4 | 6526.9250 | 0.6617 |
| 200 | 15 | random/8 | 6271.4250 | 0.6346 |
| 200 | 15 | shortest_route_first/16 | 6410.4750 | 0.6510 |
| 200 | 15 | shortest_route_first/4 | 6680.2000 | 0.6789 |
| 200 | 15 | shortest_route_first/8 | 6421.4500 | 0.6521 |
| 200 | 30 | longest_route_first/16 | 6296.8250 | 0.6391 |
| 200 | 30 | longest_route_first/4 | 6552.3750 | 0.6657 |
| 200 | 30 | longest_route_first/8 | 6266.4000 | 0.6343 |
| 200 | 30 | most_delayed_first/16 | 6260.6000 | 0.6345 |
| 200 | 30 | most_delayed_first/4 | 6487.5500 | 0.6576 |
| 200 | 30 | most_delayed_first/8 | 6168.9250 | 0.6245 |
| 200 | 30 | random/16 | 5979.7500 | 0.6063 |
| 200 | 30 | random/4 | 6213.7250 | 0.6303 |
| 200 | 30 | random/8 | 5857.8000 | 0.5924 |
| 200 | 30 | shortest_route_first/16 | 6011.7000 | 0.6101 |
| 200 | 30 | shortest_route_first/4 | 6463.7500 | 0.6568 |
| 200 | 30 | shortest_route_first/8 | 6174.6750 | 0.6263 |
| 400 | 5 | longest_route_first/16 | 34703.6000 | 0.9430 |
| 400 | 5 | longest_route_first/4 | 33365.6250 | 0.9058 |
| 400 | 5 | longest_route_first/8 | 33658.3500 | 0.9128 |
| 400 | 5 | most_delayed_first/16 | 35231.4750 | 0.9570 |
| 400 | 5 | most_delayed_first/4 | 33560.1000 | 0.9102 |
| 400 | 5 | most_delayed_first/8 | 34120.4750 | 0.9252 |
| 400 | 5 | random/16 | 34555.1250 | 0.9377 |
| 400 | 5 | random/4 | 33210.7250 | 0.9014 |
| 400 | 5 | random/8 | 33773.4000 | 0.9157 |
| 400 | 5 | shortest_route_first/16 | 34677.6750 | 0.9420 |
| 400 | 5 | shortest_route_first/4 | 33411.1000 | 0.9064 |
| 400 | 5 | shortest_route_first/8 | 33751.8500 | 0.9170 |
| 400 | 15 | longest_route_first/16 | 31819.1500 | 0.8613 |
| 400 | 15 | longest_route_first/4 | 29973.6500 | 0.8122 |
| 400 | 15 | longest_route_first/8 | 29961.4000 | 0.8122 |
| 400 | 15 | most_delayed_first/16 | 32917.9250 | 0.8921 |
| 400 | 15 | most_delayed_first/4 | 30064.6000 | 0.8154 |
| 400 | 15 | most_delayed_first/8 | 30807.4750 | 0.8327 |
| 400 | 15 | random/16 | 31403.2750 | 0.8494 |
| 400 | 15 | random/4 | 29745.7000 | 0.8056 |
| 400 | 15 | random/8 | 30412.6750 | 0.8216 |
| 400 | 15 | shortest_route_first/16 | 31851.0750 | 0.8632 |
| 400 | 15 | shortest_route_first/4 | 30050.8750 | 0.8139 |
| 400 | 15 | shortest_route_first/8 | 29974.9500 | 0.8146 |
| 400 | 30 | longest_route_first/16 | 28710.3250 | 0.7768 |
| 400 | 30 | longest_route_first/4 | 27401.2250 | 0.7467 |
| 400 | 30 | longest_route_first/8 | 27046.3500 | 0.7349 |
| 400 | 30 | most_delayed_first/16 | 30432.4250 | 0.8243 |
| 400 | 30 | most_delayed_first/4 | 27340.4750 | 0.7451 |
| 400 | 30 | most_delayed_first/8 | 27934.7500 | 0.7548 |
| 400 | 30 | random/16 | 28423.7500 | 0.7696 |
| 400 | 30 | random/4 | 26899.8000 | 0.7325 |
| 400 | 30 | random/8 | 27436.2250 | 0.7406 |
| 400 | 30 | shortest_route_first/16 | 28571.2250 | 0.7733 |
| 400 | 30 | shortest_route_first/4 | 27508.0250 | 0.7477 |
| 400 | 30 | shortest_route_first/8 | 26812.6500 | 0.7310 |
