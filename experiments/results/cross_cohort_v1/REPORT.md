# T16g — Frozen cross-cohort benchmark
Original panel replay verified against T16e; additional cohorts not final test.
## Primary comparison: broad-cohort joint recall@500
| cohort | method | budget | metric | baseline | delta | lo | hi |
| --- | --- | --- | --- | --- | --- | --- | --- |
| additional_broad | curator_aa_tags | 500 | joint | popularity_tags | 0.023333 | 0.01 | 0.036667 |
## Full results
| cohort | method | budget | queries | recall | conditional_recall | joint_count | joint_recall | conditional_joint_recall | exact_top5 | exact_top10 | mrr10 | fill | candidate_coverage | local_combined_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| original_head | popularity | 100 | 450 | 0.07 | 0.075359 | 4 | 0.0088889 | 0.010256 | 0 | 0 | 0 | 1 | 0.0011993 | 0.71778 |
| original_head | tags_df3 | 100 | 450 | 0.11333 | 0.12201 | 24 | 0.053333 | 0.061538 | 2 | 3 | 0.0012222 | 0.98667 | 0.16828 | 23.908 |
| original_head | curator_aa | 100 | 450 | 0.12111 | 0.13038 | 15 | 0.033333 | 0.038462 | 1 | 1 | 0.00055556 | 1 | 0.025773 | 7.5064 |
| original_head | playlist_common | 100 | 450 | 0.15889 | 0.17105 | 27 | 0.06 | 0.069231 | 0 | 0 | 0 | 1 | 0.086078 | 7.2711 |
| original_head | popularity_tags | 100 | 450 | 0.12667 | 0.13636 | 23 | 0.051111 | 0.058974 | 0 | 0 | 0 | 1 | 0.11122 | 25.523 |
| original_head | curator_aa_tags | 100 | 450 | 0.15444 | 0.16627 | 32 | 0.071111 | 0.082051 | 0 | 0 | 0 | 1 | 0.11847 | 31.892 |
| original_head | playlist_aa_tags | 100 | 450 | 0.16111 | 0.17344 | 33 | 0.073333 | 0.084615 | 1 | 2 | 0.00096296 | 1 | 0.15427 | 31.59 |
| original_head | popularity | 500 | 450 | 0.19444 | 0.20933 | 27 | 0.06 | 0.069231 | 0 | 0 | 0 | 1 | 0.0059023 | 0.67724 |
| original_head | tags_df3 | 500 | 450 | 0.20333 | 0.2189 | 39 | 0.086667 | 0.1 | 2 | 3 | 0.0012222 | 0.98431 | 0.37302 | 23.94 |
| original_head | curator_aa | 500 | 450 | 0.29556 | 0.31818 | 51 | 0.11333 | 0.13077 | 1 | 1 | 0.00055556 | 1 | 0.073615 | 7.479 |
| original_head | playlist_common | 500 | 450 | 0.29111 | 0.3134 | 60 | 0.13333 | 0.15385 | 0 | 0 | 0 | 1 | 0.23261 | 7.2897 |
| original_head | popularity_tags | 500 | 450 | 0.26111 | 0.2811 | 51 | 0.11333 | 0.13077 | 0 | 0 | 0 | 1 | 0.26722 | 25.967 |
| original_head | curator_aa_tags | 500 | 450 | 0.30667 | 0.33014 | 59 | 0.13111 | 0.15128 | 0 | 0 | 0 | 1 | 0.28305 | 32.34 |
| original_head | playlist_aa_tags | 500 | 450 | 0.29 | 0.3122 | 59 | 0.13111 | 0.15128 | 1 | 2 | 0.00096296 | 1 | 0.42058 | 32.144 |
| additional_head | popularity | 100 | 600 | 0.055 | 0.060219 | 6 | 0.01 | 0.011834 | 0 | 0 | 0 | 1 | 0.0011993 | 0.70426 |
| additional_head | tags_df3 | 100 | 600 | 0.099167 | 0.10858 | 27 | 0.045 | 0.053254 | 0 | 0 | 0 | 0.9859 | 0.19054 | 23.468 |
| additional_head | curator_aa | 100 | 600 | 0.12917 | 0.14142 | 23 | 0.038333 | 0.045365 | 0 | 0 | 0 | 1 | 0.029371 | 7.2345 |
| additional_head | playlist_common | 100 | 600 | 0.1575 | 0.17245 | 37 | 0.061667 | 0.072978 | 0 | 0 | 0 | 1 | 0.099658 | 7.1481 |
| additional_head | popularity_tags | 100 | 600 | 0.1 | 0.10949 | 21 | 0.035 | 0.04142 | 0 | 0 | 0 | 1 | 0.12899 | 25.054 |
| additional_head | curator_aa_tags | 100 | 600 | 0.15 | 0.16423 | 34 | 0.056667 | 0.067061 | 1 | 1 | 0.00033333 | 1 | 0.13678 | 30.929 |
| additional_head | playlist_aa_tags | 100 | 600 | 0.15333 | 0.16788 | 37 | 0.061667 | 0.072978 | 0 | 0 | 0 | 1 | 0.1789 | 31.029 |
| additional_head | popularity | 500 | 600 | 0.18333 | 0.20073 | 33 | 0.055 | 0.065089 | 0 | 0 | 0 | 1 | 0.0059023 | 0.66092 |
| additional_head | tags_df3 | 500 | 600 | 0.19667 | 0.21533 | 54 | 0.09 | 0.10651 | 0 | 0 | 0 | 0.98456 | 0.40995 | 23.457 |
| additional_head | curator_aa | 500 | 600 | 0.28667 | 0.31387 | 77 | 0.12833 | 0.15187 | 0 | 0 | 0 | 1 | 0.084455 | 7.2296 |
| additional_head | playlist_common | 500 | 600 | 0.275 | 0.30109 | 69 | 0.115 | 0.13609 | 0 | 0 | 0 | 1 | 0.2697 | 7.1474 |
| additional_head | popularity_tags | 500 | 600 | 0.24583 | 0.26916 | 63 | 0.105 | 0.12426 | 0 | 0 | 0 | 1 | 0.29553 | 25.371 |
| additional_head | curator_aa_tags | 500 | 600 | 0.29583 | 0.32391 | 85 | 0.14167 | 0.16765 | 1 | 1 | 0.00033333 | 1 | 0.31285 | 31.4 |
| additional_head | playlist_aa_tags | 500 | 600 | 0.28167 | 0.30839 | 75 | 0.125 | 0.14793 | 0 | 0 | 0 | 1 | 0.46919 | 31.629 |
| additional_broad | popularity | 100 | 600 | 0.033333 | 0.040404 | 1 | 0.0016667 | 0.002439 | 0 | 0 | 0 | 1 | 0.0011875 | 0.70202 |
| additional_broad | tags_df3 | 100 | 600 | 0.079167 | 0.09596 | 14 | 0.023333 | 0.034146 | 0 | 0 | 0 | 0.98 | 0.3066 | 22.262 |
| additional_broad | curator_aa | 100 | 600 | 0.078333 | 0.094949 | 8 | 0.013333 | 0.019512 | 0 | 0 | 0 | 1 | 0.12527 | 6.2151 |
| additional_broad | playlist_common | 100 | 600 | 0.10167 | 0.12323 | 19 | 0.031667 | 0.046341 | 1 | 1 | 0.00041667 | 0.95233 | 0.19566 | 6.787 |
| additional_broad | popularity_tags | 100 | 600 | 0.073333 | 0.088889 | 11 | 0.018333 | 0.026829 | 0 | 0 | 0 | 1 | 0.20984 | 23.829 |
| additional_broad | curator_aa_tags | 100 | 600 | 0.10417 | 0.12626 | 20 | 0.033333 | 0.04878 | 0 | 1 | 0.00016667 | 1 | 0.2544 | 28.594 |
| additional_broad | playlist_aa_tags | 100 | 600 | 0.11083 | 0.13434 | 24 | 0.04 | 0.058537 | 0 | 0 | 0 | 1 | 0.34116 | 29.621 |
| additional_broad | popularity | 500 | 600 | 0.1025 | 0.12424 | 13 | 0.021667 | 0.031707 | 0 | 0 | 0 | 1 | 0.0058906 | 0.65784 |
| additional_broad | tags_df3 | 500 | 600 | 0.16667 | 0.20202 | 38 | 0.063333 | 0.092683 | 0 | 0 | 0 | 0.97754 | 0.58709 | 22.267 |
| additional_broad | curator_aa | 500 | 600 | 0.1725 | 0.20909 | 26 | 0.043333 | 0.063415 | 0 | 0 | 0 | 0.99753 | 0.37077 | 6.2106 |
| additional_broad | playlist_common | 500 | 600 | 0.15 | 0.18182 | 30 | 0.05 | 0.073171 | 1 | 1 | 0.00041667 | 0.72928 | 0.44489 | 6.7871 |
| additional_broad | popularity_tags | 500 | 600 | 0.185 | 0.22424 | 33 | 0.055 | 0.080488 | 0 | 0 | 0 | 1 | 0.45898 | 24.271 |
| additional_broad | curator_aa_tags | 500 | 600 | 0.22 | 0.26667 | 47 | 0.078333 | 0.11463 | 0 | 1 | 0.00016667 | 0.99958 | 0.5557 | 29.104 |
| additional_broad | playlist_aa_tags | 500 | 600 | 0.20417 | 0.24747 | 49 | 0.081667 | 0.11951 | 0 | 0 | 0 | 0.99601 | 0.68535 | 30.045 |
![Joint recall across cohorts](joint_recall.png)
## K500 subgroup support
| cohort | method | budget | group | positions | hits | recall |
| --- | --- | --- | --- | --- | --- | --- |
| original_head | popularity | 500 | known | 836 | 175 | 0.20933 |
| original_head | popularity | 500 | tail | 179 | 0 | 0 |
| original_head | popularity | 500 | isolated | 8 | 0 | 0 |
| original_head | popularity | 500 | window_unsupported_known | 42 | 0 | 0 |
| original_head | popularity | 500 | unseen | 64 | 0 | 0 |
| original_head | tags_df3 | 500 | known | 836 | 183 | 0.2189 |
| original_head | tags_df3 | 500 | tail | 179 | 18 | 0.10056 |
| original_head | tags_df3 | 500 | isolated | 8 | 0 | 0 |
| original_head | tags_df3 | 500 | window_unsupported_known | 42 | 3 | 0.071429 |
| original_head | tags_df3 | 500 | unseen | 64 | 0 | 0 |
| original_head | curator_aa | 500 | known | 836 | 266 | 0.31818 |
| original_head | curator_aa | 500 | tail | 179 | 0 | 0 |
| original_head | curator_aa | 500 | isolated | 8 | 0 | 0 |
| original_head | curator_aa | 500 | window_unsupported_known | 42 | 0 | 0 |
| original_head | curator_aa | 500 | unseen | 64 | 0 | 0 |
| original_head | playlist_common | 500 | known | 836 | 262 | 0.3134 |
| original_head | playlist_common | 500 | tail | 179 | 3 | 0.01676 |
| original_head | playlist_common | 500 | isolated | 8 | 0 | 0 |
| original_head | playlist_common | 500 | window_unsupported_known | 42 | 0 | 0 |
| original_head | playlist_common | 500 | unseen | 64 | 0 | 0 |
| original_head | popularity_tags | 500 | known | 836 | 235 | 0.2811 |
| original_head | popularity_tags | 500 | tail | 179 | 12 | 0.067039 |
| original_head | popularity_tags | 500 | isolated | 8 | 0 | 0 |
| original_head | popularity_tags | 500 | window_unsupported_known | 42 | 3 | 0.071429 |
| original_head | popularity_tags | 500 | unseen | 64 | 0 | 0 |
| original_head | curator_aa_tags | 500 | known | 836 | 276 | 0.33014 |
| original_head | curator_aa_tags | 500 | tail | 179 | 12 | 0.067039 |
| original_head | curator_aa_tags | 500 | isolated | 8 | 0 | 0 |
| original_head | curator_aa_tags | 500 | window_unsupported_known | 42 | 3 | 0.071429 |
| original_head | curator_aa_tags | 500 | unseen | 64 | 0 | 0 |
| original_head | playlist_aa_tags | 500 | known | 836 | 261 | 0.3122 |
| original_head | playlist_aa_tags | 500 | tail | 179 | 13 | 0.072626 |
| original_head | playlist_aa_tags | 500 | isolated | 8 | 0 | 0 |
| original_head | playlist_aa_tags | 500 | window_unsupported_known | 42 | 3 | 0.071429 |
| original_head | playlist_aa_tags | 500 | unseen | 64 | 0 | 0 |
| additional_head | popularity | 500 | known | 1096 | 220 | 0.20073 |
| additional_head | popularity | 500 | tail | 277 | 0 | 0 |
| additional_head | popularity | 500 | isolated | 19 | 0 | 0 |
| additional_head | popularity | 500 | window_unsupported_known | 80 | 0 | 0 |
| additional_head | popularity | 500 | unseen | 104 | 0 | 0 |
| additional_head | tags_df3 | 500 | known | 1096 | 236 | 0.21533 |
| additional_head | tags_df3 | 500 | tail | 277 | 30 | 0.1083 |
| additional_head | tags_df3 | 500 | isolated | 19 | 1 | 0.052632 |
| additional_head | tags_df3 | 500 | window_unsupported_known | 80 | 7 | 0.0875 |
| additional_head | tags_df3 | 500 | unseen | 104 | 0 | 0 |
| additional_head | curator_aa | 500 | known | 1096 | 344 | 0.31387 |
| additional_head | curator_aa | 500 | tail | 277 | 2 | 0.0072202 |
| additional_head | curator_aa | 500 | isolated | 19 | 0 | 0 |
| additional_head | curator_aa | 500 | window_unsupported_known | 80 | 0 | 0 |
| additional_head | curator_aa | 500 | unseen | 104 | 0 | 0 |
| additional_head | playlist_common | 500 | known | 1096 | 330 | 0.30109 |
| additional_head | playlist_common | 500 | tail | 277 | 7 | 0.025271 |
| additional_head | playlist_common | 500 | isolated | 19 | 0 | 0 |
| additional_head | playlist_common | 500 | window_unsupported_known | 80 | 0 | 0 |
| additional_head | playlist_common | 500 | unseen | 104 | 0 | 0 |
| additional_head | popularity_tags | 500 | known | 1096 | 295 | 0.26916 |
| additional_head | popularity_tags | 500 | tail | 277 | 22 | 0.079422 |
| additional_head | popularity_tags | 500 | isolated | 19 | 1 | 0.052632 |
| additional_head | popularity_tags | 500 | window_unsupported_known | 80 | 4 | 0.05 |
| additional_head | popularity_tags | 500 | unseen | 104 | 0 | 0 |
| additional_head | curator_aa_tags | 500 | known | 1096 | 355 | 0.32391 |
| additional_head | curator_aa_tags | 500 | tail | 277 | 23 | 0.083032 |
| additional_head | curator_aa_tags | 500 | isolated | 19 | 1 | 0.052632 |
| additional_head | curator_aa_tags | 500 | window_unsupported_known | 80 | 4 | 0.05 |
| additional_head | curator_aa_tags | 500 | unseen | 104 | 0 | 0 |
| additional_head | playlist_aa_tags | 500 | known | 1096 | 338 | 0.30839 |
| additional_head | playlist_aa_tags | 500 | tail | 277 | 25 | 0.090253 |
| additional_head | playlist_aa_tags | 500 | isolated | 19 | 1 | 0.052632 |
| additional_head | playlist_aa_tags | 500 | window_unsupported_known | 80 | 4 | 0.05 |
| additional_head | playlist_aa_tags | 500 | unseen | 104 | 0 | 0 |
| additional_broad | popularity | 500 | known | 990 | 123 | 0.12424 |
| additional_broad | popularity | 500 | tail | 376 | 0 | 0 |
| additional_broad | popularity | 500 | isolated | 24 | 0 | 0 |
| additional_broad | popularity | 500 | window_unsupported_known | 106 | 0 | 0 |
| additional_broad | popularity | 500 | unseen | 210 | 0 | 0 |
| additional_broad | tags_df3 | 500 | known | 990 | 200 | 0.20202 |
| additional_broad | tags_df3 | 500 | tail | 376 | 68 | 0.18085 |
| additional_broad | tags_df3 | 500 | isolated | 24 | 5 | 0.20833 |
| additional_broad | tags_df3 | 500 | window_unsupported_known | 106 | 17 | 0.16038 |
| additional_broad | tags_df3 | 500 | unseen | 210 | 0 | 0 |
| additional_broad | curator_aa | 500 | known | 990 | 207 | 0.20909 |
| additional_broad | curator_aa | 500 | tail | 376 | 15 | 0.039894 |
| additional_broad | curator_aa | 500 | isolated | 24 | 1 | 0.041667 |
| additional_broad | curator_aa | 500 | window_unsupported_known | 106 | 2 | 0.018868 |
| additional_broad | curator_aa | 500 | unseen | 210 | 0 | 0 |
| additional_broad | playlist_common | 500 | known | 990 | 180 | 0.18182 |
| additional_broad | playlist_common | 500 | tail | 376 | 28 | 0.074468 |
| additional_broad | playlist_common | 500 | isolated | 24 | 1 | 0.041667 |
| additional_broad | playlist_common | 500 | window_unsupported_known | 106 | 4 | 0.037736 |
| additional_broad | playlist_common | 500 | unseen | 210 | 0 | 0 |
| additional_broad | popularity_tags | 500 | known | 990 | 222 | 0.22424 |
| additional_broad | popularity_tags | 500 | tail | 376 | 49 | 0.13032 |
| additional_broad | popularity_tags | 500 | isolated | 24 | 3 | 0.125 |
| additional_broad | popularity_tags | 500 | window_unsupported_known | 106 | 14 | 0.13208 |
| additional_broad | popularity_tags | 500 | unseen | 210 | 0 | 0 |
| additional_broad | curator_aa_tags | 500 | known | 990 | 264 | 0.26667 |
| additional_broad | curator_aa_tags | 500 | tail | 376 | 55 | 0.14628 |
| additional_broad | curator_aa_tags | 500 | isolated | 24 | 3 | 0.125 |
| additional_broad | curator_aa_tags | 500 | window_unsupported_known | 106 | 14 | 0.13208 |
| additional_broad | curator_aa_tags | 500 | unseen | 210 | 0 | 0 |
| additional_broad | playlist_aa_tags | 500 | known | 990 | 245 | 0.24747 |
| additional_broad | playlist_aa_tags | 500 | tail | 376 | 70 | 0.18617 |
| additional_broad | playlist_aa_tags | 500 | isolated | 24 | 3 | 0.125 |
| additional_broad | playlist_aa_tags | 500 | window_unsupported_known | 106 | 16 | 0.15094 |
| additional_broad | playlist_aa_tags | 500 | unseen | 210 | 0 | 0 |
Primary contrast fixed before scoring: curator AA+DF3 vs popularity+DF3 tags on broad joint recall@500. All secondary intervals exploratory, no multiplicity adjustment. Same validation period, not an independent population sample. Unknown tracks remain misses. Fixed rank-product decoder depth100; no trained reranking. Timing includes top1000 channel sorting, no cloud. No model tuning on additional cohorts.
