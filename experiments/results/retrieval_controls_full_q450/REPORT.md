# T14b — Retrieval confound controls
Rayyan Pasha · frozen reused validation; no new final test

## Source tag quality
| reason | associations |
| --- | --- |
| empty_tag | 2 |
| positive | 1987010 |
| zero | 292127 |
Vocabulary: 221,438 before filtering, 65,629 at predeclared DF>=3; tracks with retained tags 67,083. Raw SQL rejection groups may differ from Python Unicode whitespace normalization; investigate discrepancies rather than forcing equality.
## Controlled retrieval
| budget | method | recall | both_retrieved | pair_recall | retrieval_only_exact_top5_depth20 | local_two_slot_p95_ms |
| --- | --- | --- | --- | --- | --- | --- |
| 100 | popularity | 0.07 | 4 | 0.0088889 | 0 | 0.53712 |
| 100 | graph | 0.077778 | 5 | 0.011111 | 0 | 1.5254 |
| 100 | graph_explicit_fill | 0.077778 | 5 | 0.011111 | 0 | 3.2418 |
| 100 | tags | 0.10778 | 20 | 0.044444 | 2 | 24.327 |
| 100 | tags_df3 | 0.11333 | 24 | 0.053333 | 2 | 23.566 |
| 100 | tags_binary_df3 | 0.10222 | 16 | 0.035556 | 2 | 23.556 |
| 100 | graph_tags | 0.12556 | 25 | 0.055556 | 0 | 26.866 |
| 100 | pop_tags | 0.12111 | 20 | 0.044444 | 0 | 25.853 |
| 100 | explicit_graph_tags | 0.12556 | 25 | 0.055556 | 0 | 28.489 |
| 100 | graph_tags_df3 | 0.12556 | 27 | 0.06 | 0 | 26.066 |
| 100 | graph_tags_binary_df3 | 0.11889 | 21 | 0.046667 | 0 | 26.007 |
| 500 | popularity | 0.19444 | 27 | 0.06 | 0 | 0.53712 |
| 500 | graph | 0.21444 | 28 | 0.062222 | 0 | 1.5254 |
| 500 | graph_explicit_fill | 0.21444 | 28 | 0.062222 | 0 | 3.2418 |
| 500 | tags | 0.20667 | 42 | 0.093333 | 2 | 24.327 |
| 500 | tags_df3 | 0.20333 | 39 | 0.086667 | 2 | 23.566 |
| 500 | tags_binary_df3 | 0.2 | 37 | 0.082222 | 2 | 23.556 |
| 500 | graph_tags | 0.25667 | 50 | 0.11111 | 0 | 27.215 |
| 500 | pop_tags | 0.25222 | 48 | 0.10667 | 0 | 26.299 |
| 500 | explicit_graph_tags | 0.25667 | 50 | 0.11111 | 0 | 28.872 |
| 500 | graph_tags_df3 | 0.26222 | 51 | 0.11333 | 0 | 26.484 |
| 500 | graph_tags_binary_df3 | 0.25444 | 49 | 0.10889 | 0 | 26.421 |
![Controls](controls.png)
Explicit graph fill puts evidence-bearing graph candidates first then popularity; unlike smoothed graph it never lets prior-only items outrank evidence. Pop+tags controls for whether graph contributes beyond popularity. Binary DF3 tags isolate the effect of weight values conditional on rare-tag filtering.
## Same/different-artist and tail analysis
| budget | method | group | positions | hits | recall |
| --- | --- | --- | --- | --- | --- |
| 100 | popularity | tail | 179 | 0 | 0 |
| 100 | popularity | isolated | 8 | 0 | 0 |
| 100 | popularity | same_endpoint_artist | 64 | 8 | 0.125 |
| 100 | popularity | different_endpoint_artist | 722 | 44 | 0.060942 |
| 100 | graph | tail | 179 | 0 | 0 |
| 100 | graph | isolated | 8 | 0 | 0 |
| 100 | graph | same_endpoint_artist | 64 | 21 | 0.32812 |
| 100 | graph | different_endpoint_artist | 722 | 42 | 0.058172 |
| 100 | graph_explicit_fill | tail | 179 | 0 | 0 |
| 100 | graph_explicit_fill | isolated | 8 | 0 | 0 |
| 100 | graph_explicit_fill | same_endpoint_artist | 64 | 21 | 0.32812 |
| 100 | graph_explicit_fill | different_endpoint_artist | 722 | 42 | 0.058172 |
| 100 | tags | tail | 179 | 7 | 0.039106 |
| 100 | tags | isolated | 8 | 0 | 0 |
| 100 | tags | same_endpoint_artist | 64 | 50 | 0.78125 |
| 100 | tags | different_endpoint_artist | 722 | 42 | 0.058172 |
| 100 | tags_df3 | tail | 179 | 6 | 0.03352 |
| 100 | tags_df3 | isolated | 8 | 0 | 0 |
| 100 | tags_df3 | same_endpoint_artist | 64 | 52 | 0.8125 |
| 100 | tags_df3 | different_endpoint_artist | 722 | 44 | 0.060942 |
| 100 | tags_binary_df3 | tail | 179 | 5 | 0.027933 |
| 100 | tags_binary_df3 | isolated | 8 | 0 | 0 |
| 100 | tags_binary_df3 | same_endpoint_artist | 64 | 41 | 0.64062 |
| 100 | tags_binary_df3 | different_endpoint_artist | 722 | 48 | 0.066482 |
| 100 | graph_tags | tail | 179 | 5 | 0.027933 |
| 100 | graph_tags | isolated | 8 | 0 | 0 |
| 100 | graph_tags | same_endpoint_artist | 64 | 47 | 0.73438 |
| 100 | graph_tags | different_endpoint_artist | 722 | 60 | 0.083102 |
| 100 | pop_tags | tail | 179 | 5 | 0.027933 |
| 100 | pop_tags | isolated | 8 | 0 | 0 |
| 100 | pop_tags | same_endpoint_artist | 64 | 42 | 0.65625 |
| 100 | pop_tags | different_endpoint_artist | 722 | 55 | 0.076177 |
| 100 | explicit_graph_tags | tail | 179 | 5 | 0.027933 |
| 100 | explicit_graph_tags | isolated | 8 | 0 | 0 |
| 100 | explicit_graph_tags | same_endpoint_artist | 64 | 47 | 0.73438 |
| 100 | explicit_graph_tags | different_endpoint_artist | 722 | 60 | 0.083102 |
| 100 | graph_tags_df3 | tail | 179 | 5 | 0.027933 |
| 100 | graph_tags_df3 | isolated | 8 | 0 | 0 |
| 100 | graph_tags_df3 | same_endpoint_artist | 64 | 50 | 0.78125 |
| 100 | graph_tags_df3 | different_endpoint_artist | 722 | 57 | 0.078947 |
| 100 | graph_tags_binary_df3 | tail | 179 | 3 | 0.01676 |
| 100 | graph_tags_binary_df3 | isolated | 8 | 0 | 0 |
| 100 | graph_tags_binary_df3 | same_endpoint_artist | 64 | 43 | 0.67188 |
| 100 | graph_tags_binary_df3 | different_endpoint_artist | 722 | 59 | 0.081717 |
| 500 | popularity | tail | 179 | 0 | 0 |
| 500 | popularity | isolated | 8 | 0 | 0 |
| 500 | popularity | same_endpoint_artist | 64 | 14 | 0.21875 |
| 500 | popularity | different_endpoint_artist | 722 | 144 | 0.19945 |
| 500 | graph | tail | 179 | 0 | 0 |
| 500 | graph | isolated | 8 | 0 | 0 |
| 500 | graph | same_endpoint_artist | 64 | 26 | 0.40625 |
| 500 | graph | different_endpoint_artist | 722 | 148 | 0.20499 |
| 500 | graph_explicit_fill | tail | 179 | 0 | 0 |
| 500 | graph_explicit_fill | isolated | 8 | 0 | 0 |
| 500 | graph_explicit_fill | same_endpoint_artist | 64 | 26 | 0.40625 |
| 500 | graph_explicit_fill | different_endpoint_artist | 722 | 148 | 0.20499 |
| 500 | tags | tail | 179 | 18 | 0.10056 |
| 500 | tags | isolated | 8 | 0 | 0 |
| 500 | tags | same_endpoint_artist | 64 | 56 | 0.875 |
| 500 | tags | different_endpoint_artist | 722 | 121 | 0.16759 |
| 500 | tags_df3 | tail | 179 | 18 | 0.10056 |
| 500 | tags_df3 | isolated | 8 | 0 | 0 |
| 500 | tags_df3 | same_endpoint_artist | 64 | 55 | 0.85938 |
| 500 | tags_df3 | different_endpoint_artist | 722 | 119 | 0.16482 |
| 500 | tags_binary_df3 | tail | 179 | 15 | 0.083799 |
| 500 | tags_binary_df3 | isolated | 8 | 0 | 0 |
| 500 | tags_binary_df3 | same_endpoint_artist | 64 | 56 | 0.875 |
| 500 | tags_binary_df3 | different_endpoint_artist | 722 | 117 | 0.16205 |
| 500 | graph_tags | tail | 179 | 12 | 0.067039 |
| 500 | graph_tags | isolated | 8 | 0 | 0 |
| 500 | graph_tags | same_endpoint_artist | 64 | 55 | 0.85938 |
| 500 | graph_tags | different_endpoint_artist | 722 | 156 | 0.21607 |
| 500 | pop_tags | tail | 179 | 12 | 0.067039 |
| 500 | pop_tags | isolated | 8 | 0 | 0 |
| 500 | pop_tags | same_endpoint_artist | 64 | 54 | 0.84375 |
| 500 | pop_tags | different_endpoint_artist | 722 | 154 | 0.2133 |
| 500 | explicit_graph_tags | tail | 179 | 12 | 0.067039 |
| 500 | explicit_graph_tags | isolated | 8 | 0 | 0 |
| 500 | explicit_graph_tags | same_endpoint_artist | 64 | 55 | 0.85938 |
| 500 | explicit_graph_tags | different_endpoint_artist | 722 | 156 | 0.21607 |
| 500 | graph_tags_df3 | tail | 179 | 12 | 0.067039 |
| 500 | graph_tags_df3 | isolated | 8 | 0 | 0 |
| 500 | graph_tags_df3 | same_endpoint_artist | 64 | 56 | 0.875 |
| 500 | graph_tags_df3 | different_endpoint_artist | 722 | 160 | 0.22161 |
| 500 | graph_tags_binary_df3 | tail | 179 | 7 | 0.039106 |
| 500 | graph_tags_binary_df3 | isolated | 8 | 0 | 0 |
| 500 | graph_tags_binary_df3 | same_endpoint_artist | 64 | 53 | 0.82812 |
| 500 | graph_tags_binary_df3 | different_endpoint_artist | 722 | 157 | 0.21745 |
Same artist uses verified artist IDs, requires both endpoint and target artist IDs; unknowns separately reported. Counts are not proof of shortcut use.
## Paired effects against popularity+tags
| budget | method | baseline | metric | delta | lo | hi |
| --- | --- | --- | --- | --- | --- | --- |
| 100 | popularity | pop_tags | position | -0.051111 | -0.073333 | -0.03 |
| 100 | popularity | pop_tags | pair | -0.035556 | -0.055556 | -0.017778 |
| 100 | graph | pop_tags | position | -0.043333 | -0.066667 | -0.018889 |
| 100 | graph | pop_tags | pair | -0.033333 | -0.053333 | -0.011111 |
| 100 | graph_explicit_fill | pop_tags | position | -0.043333 | -0.066667 | -0.018889 |
| 100 | graph_explicit_fill | pop_tags | pair | -0.033333 | -0.053333 | -0.011111 |
| 100 | tags | pop_tags | position | -0.013333 | -0.03 | 0.0033333 |
| 100 | tags | pop_tags | pair | 0 | -0.013333 | 0.011167 |
| 100 | tags_df3 | pop_tags | position | -0.0077778 | -0.024444 | 0.0088889 |
| 100 | tags_df3 | pop_tags | pair | 0.0088889 | -0.0044444 | 0.022222 |
| 100 | tags_binary_df3 | pop_tags | position | -0.018889 | -0.036667 | -0.0011111 |
| 100 | tags_binary_df3 | pop_tags | pair | -0.0088889 | -0.022222 | 0.0044444 |
| 100 | graph_tags | pop_tags | position | 0.0044444 | -0.013333 | 0.023333 |
| 100 | graph_tags | pop_tags | pair | 0.011111 | -0.0022222 | 0.026667 |
| 100 | pop_tags | pop_tags | position | 0 | 0 | 0 |
| 100 | pop_tags | pop_tags | pair | 0 | 0 | 0 |
| 100 | explicit_graph_tags | pop_tags | position | 0.0044444 | -0.013333 | 0.023333 |
| 100 | explicit_graph_tags | pop_tags | pair | 0.011111 | -0.0022222 | 0.026667 |
| 100 | graph_tags_df3 | pop_tags | position | 0.0044444 | -0.014444 | 0.023333 |
| 100 | graph_tags_df3 | pop_tags | pair | 0.015556 | 0 | 0.031111 |
| 100 | graph_tags_binary_df3 | pop_tags | position | -0.0022222 | -0.022222 | 0.018889 |
| 100 | graph_tags_binary_df3 | pop_tags | pair | 0.0022222 | -0.013333 | 0.017778 |
| 500 | popularity | pop_tags | position | -0.057778 | -0.085556 | -0.031111 |
| 500 | popularity | pop_tags | pair | -0.046667 | -0.073333 | -0.02 |
| 500 | graph | pop_tags | position | -0.037778 | -0.063333 | -0.012222 |
| 500 | graph | pop_tags | pair | -0.044444 | -0.073333 | -0.015556 |
| 500 | graph_explicit_fill | pop_tags | position | -0.037778 | -0.063333 | -0.012222 |
| 500 | graph_explicit_fill | pop_tags | pair | -0.044444 | -0.073333 | -0.015556 |
| 500 | tags | pop_tags | position | -0.045556 | -0.068889 | -0.022222 |
| 500 | tags | pop_tags | pair | -0.013333 | -0.035556 | 0.0088889 |
| 500 | tags_df3 | pop_tags | position | -0.048889 | -0.07225 | -0.025556 |
| 500 | tags_df3 | pop_tags | pair | -0.02 | -0.042222 | 0.0022222 |
| 500 | tags_binary_df3 | pop_tags | position | -0.052222 | -0.076667 | -0.026667 |
| 500 | tags_binary_df3 | pop_tags | pair | -0.024444 | -0.046667 | -0.0022222 |
| 500 | graph_tags | pop_tags | position | 0.0044444 | -0.01 | 0.02 |
| 500 | graph_tags | pop_tags | pair | 0.0044444 | -0.011167 | 0.022222 |
| 500 | pop_tags | pop_tags | position | 0 | 0 | 0 |
| 500 | pop_tags | pop_tags | pair | 0 | 0 | 0 |
| 500 | explicit_graph_tags | pop_tags | position | 0.0044444 | -0.01 | 0.02 |
| 500 | explicit_graph_tags | pop_tags | pair | 0.0044444 | -0.011167 | 0.022222 |
| 500 | graph_tags_df3 | pop_tags | position | 0.01 | -0.0055556 | 0.026667 |
| 500 | graph_tags_df3 | pop_tags | pair | 0.0066667 | -0.011111 | 0.026667 |
| 500 | graph_tags_binary_df3 | pop_tags | position | 0.0022222 | -0.016667 | 0.022222 |
| 500 | graph_tags_binary_df3 | pop_tags | pair | 0.0022222 | -0.017778 | 0.024444 |
All paired effects in CSV. Unadjusted query bootstrap intervals exploratory. Timing is summed shared local channel work, not service latency. Exact top five uses the old retrieval-order decoder at depth 20, not a trained ranker. No AWS operations.
## Gate
Retain graph only if it improves on popularity controls or provides justified pair/coverage gains. Select tag representation on actual gains, not vocabulary size. If exact recovery remains low, move to a joint bridge retrieval/ranking experiment rather than more superficial channel additions.
