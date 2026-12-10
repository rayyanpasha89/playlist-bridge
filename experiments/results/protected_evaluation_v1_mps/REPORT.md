# P8 — Frozen later-period evaluation
Historical replay verified by source/notebook hashes and saved aggregate checks, not a stored original per-query ID hash. Other undocumented exposures cannot be ruled out; retrospective metadata.
| method | budget | queries | recall | joint | ndcg10 | mrr10 | slot_hit10 | exact1 | exact5 | exact10 | artist_ild5 | novelty_bits10 | displayed_pairs | conditional_recall | coverage10 | artist_gini10 | exposed_artists | artist_universe | local_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| popularity | 100 | 1000 | 0.023 | 0.001 | 0.0013326 | 0.00082639 | 0.003 | 0 | 0 | 0 | 0.53333 | 10.323 | 5 | 0.030935 | 0.00012933 | 0.99939 | 10 | 16284 | 1.0176 |
| opener | 100 | 1000 | 0.0305 | 0 | 0.0053087 | 0.0041687 | 0.009 | 0 | 0 | 0 | 0.74485 | 12.147 | 5 | 0.041022 | 0.068206 | 0.97538 | 2149 | 16284 | 1.5539 |
| aa_tags | 100 | 1000 | 0.091 | 0.033 | 0.011111 | 0.0069415 | 0.025 | 0 | 0 | 0.002 | 0.49333 | 13.362 | 5 | 0.12239 | 0.067254 | 0.9679 | 2152 | 16284 | 30.065 |
| mlp_aa_tags | 100 | 1000 | 0.0995 | 0.033 | 0.013357 | 0.0086863 | 0.029 | 0 | 0.001 | 0.001 | 0.45805 | 13.691 | 5 | 0.13383 | 0.07218 | 0.96587 | 2127 | 16284 | 44.904 |
| release | 100 | 1000 | 0.0995 | 0.033 | 0.013184 | 0.0084863 | 0.029 | 0 | 0 | 0.001 | 0.62943 | 13.691 | 5 | 0.13383 | 0.07218 | 0.96587 | 2127 | 16284 | 45.558 |
| popularity | 500 | 1000 | 0.0745 | 0.016 | 0.0013326 | 0.00082639 | 0.003 | 0 | 0 | 0 | 0.53333 | 10.323 | 5 | 0.1002 | 0.00012933 | 0.99939 | 10 | 16284 | 1.0236 |
| opener | 500 | 1000 | 0.0825 | 0.015 | 0.0053087 | 0.0041687 | 0.009 | 0 | 0 | 0 | 0.74485 | 12.147 | 5 | 0.11096 | 0.068206 | 0.97538 | 2149 | 16284 | 1.5673 |
| aa_tags | 500 | 1000 | 0.182 | 0.076 | 0.012512 | 0.0077365 | 0.0285 | 0 | 0 | 0.002 | 0.47847 | 13.247 | 5 | 0.24479 | 0.064291 | 0.97064 | 2018 | 16284 | 30.275 |
| mlp_aa_tags | 500 | 1000 | 0.2045 | 0.091 | 0.013968 | 0.0090923 | 0.0305 | 0 | 0 | 0.001 | 0.45237 | 13.632 | 5 | 0.27505 | 0.069641 | 0.96756 | 2010 | 16284 | 45.644 |
| release | 500 | 1000 | 0.2045 | 0.091 | 0.013855 | 0.0089673 | 0.0305 | 0 | 0 | 0.001 | 0.62602 | 13.632 | 5 | 0.27505 | 0.069641 | 0.96756 | 2010 | 16284 | 46.342 |
## Charter KPI accountability
| metric | observed | target | direction | status |
| --- | --- | --- | --- | --- |
| recall gain vs opener | 0.069 | 0.05 | >= | met |
| NDCG gain vs stronger simple | 0.0078749 | 0.01 | >= | missed |
| coverage | 0.07218 | 0.05 | >= | met |
| artist Gini reduction | 0 | 0.02 | >= | missed |
| artist ILD gain | 0.17138 | 0.05 | >= | met |
| NDCG loss | 0.00017358 | 0.01 | <= | met |
| deployed warm p95 ms | — | 150 | < | not measured |
## Subgroups
| method | budget | group | units | recall |
| --- | --- | --- | --- | --- |
| popularity | 100 | head | 17 | 0.029412 |
| popularity | 100 | tail | 581 | 0 |
| popularity | 100 | known_head_mid | 906 | 0.050773 |
| opener | 100 | head | 17 | 0.029412 |
| opener | 100 | tail | 581 | 0.010327 |
| opener | 100 | known_head_mid | 906 | 0.060706 |
| aa_tags | 100 | head | 17 | 0.14706 |
| aa_tags | 100 | tail | 581 | 0.091222 |
| aa_tags | 100 | known_head_mid | 906 | 0.14238 |
| mlp_aa_tags | 100 | head | 17 | 0.17647 |
| mlp_aa_tags | 100 | tail | 581 | 0.086059 |
| mlp_aa_tags | 100 | known_head_mid | 906 | 0.16446 |
| release | 100 | head | 17 | 0.17647 |
| release | 100 | tail | 581 | 0.086059 |
| release | 100 | known_head_mid | 906 | 0.16446 |
| popularity | 500 | head | 17 | 0.088235 |
| popularity | 500 | tail | 581 | 0 |
| popularity | 500 | known_head_mid | 906 | 0.16446 |
| opener | 500 | head | 17 | 0.088235 |
| opener | 500 | tail | 581 | 0.010327 |
| opener | 500 | known_head_mid | 906 | 0.1755 |
| aa_tags | 500 | head | 17 | 0.26471 |
| aa_tags | 500 | tail | 581 | 0.13941 |
| aa_tags | 500 | known_head_mid | 906 | 0.31236 |
| mlp_aa_tags | 500 | head | 17 | 0.29412 |
| mlp_aa_tags | 500 | tail | 581 | 0.16695 |
| mlp_aa_tags | 500 | known_head_mid | 906 | 0.34437 |
| release | 500 | head | 17 | 0.29412 |
| release | 500 | tail | 581 | 0.16695 |
| release | 500 | known_head_mid | 906 | 0.34437 |
| popularity | 100 | broad | 983 | 0.022889 |
| opener | 100 | broad | 983 | 0.030519 |
| aa_tags | 100 | broad | 983 | 0.090031 |
| mlp_aa_tags | 100 | broad | 983 | 0.098169 |
| release | 100 | broad | 983 | 0.098169 |
| popularity | 500 | broad | 983 | 0.074262 |
| opener | 500 | broad | 983 | 0.082401 |
| aa_tags | 500 | broad | 983 | 0.18057 |
| mlp_aa_tags | 500 | broad | 983 | 0.20295 |
| release | 500 | broad | 983 | 0.20295 |
| popularity | 100 | unseen | 513 | 0 |
| opener | 100 | unseen | 513 | 0 |
| aa_tags | 100 | unseen | 513 | 0 |
| mlp_aa_tags | 100 | unseen | 513 | 0 |
| release | 100 | unseen | 513 | 0 |
| popularity | 500 | unseen | 513 | 0 |
| opener | 500 | unseen | 513 | 0 |
| aa_tags | 500 | unseen | 513 | 0 |
| mlp_aa_tags | 500 | unseen | 513 | 0 |
| release | 500 | unseen | 513 | 0 |
Fixed reference and release, no tuning. Unknown targets are misses. Head/broad rows use query units; target-support rows use position units. Coverage over selected later-panel queries, not whole music population. Simple comparator chosen by observed aggregate NDCG; paired effects vs both shown. Local timing excludes UI/network/cloud. No coherence or causal fairness claim. No repeated tuning on these outcomes.
