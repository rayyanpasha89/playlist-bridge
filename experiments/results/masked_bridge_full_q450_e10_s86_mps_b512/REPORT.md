# T16i — Latent features and masked transformer
Original development cohort only; supplementary cohorts not scored.
## Setup
| check | value |
| --- | --- |
| training_windows | 80161 |
| latent_supported_tracks | 85051 |
| playlist_dimensions | 64 |
| tag_dimensions | 64 |
| latent_preparation_seconds | 5.1517 |
| parameters | {'mlp': 164352, 'transformer': 298752} |
| epochs | 10 |
| seed | 86 |
| torch_version | 2.15.0 |
| device | mps |
| embedding_optimizer | Adam |
| batch_size | 512 |
| cpu_threads | 8 |
| machine_architecture | arm64 |
| mps_available | True |
| mps_fallback_environment | unset |
| mps_current_allocated_bytes | 146569728 |
| mps_driver_allocated_bytes | 1122910208 |
Frozen normalized 64D playlist-membership SVD and 64D weighted tag SVD, concatenated and normalized. Both architectures share data, features, sampled objective, optimizer and fixed schedule; parameter counts differ. Bidirectional two-block four-head encoder with two learned mask tokens and learned positions; no full playlist transformer or joint probability model. In-batch positives plus 2048 shared uniform alternatives, deduplicated; other true slot and endpoints masked. Unobserved alternatives are not dislikes.
## Results
| method | budget | recall | conditional_recall | joint_count | exact_top5 | exact_top10 | mrr10 | fill | candidate_coverage | local_combined_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| popularity | 100 | 0.07 | 0.075359 | 4 | 0 | 0 | 0 | 1 | 0.0011993 | 0.7783 |
| tags_df3 | 100 | 0.11333 | 0.12201 | 24 | 2 | 3 | 0.0012222 | 0.98667 | 0.16828 | 24.046 |
| curator_aa | 100 | 0.12111 | 0.13038 | 15 | 1 | 1 | 0.00055556 | 1 | 0.025773 | 7.4379 |
| playlist_common | 100 | 0.15889 | 0.17105 | 27 | 0 | 0 | 0 | 1 | 0.086078 | 7.2986 |
| latent_cosine | 100 | 0.10222 | 0.11005 | 12 | 0 | 0 | 0 | 1 | 0.28252 | 15.8 |
| mlp | 100 | 0.12444 | 0.13397 | 22 | 0 | 0 | 0 | 1 | 0.22769 | 15.139 |
| transformer | 100 | 0.12889 | 0.13876 | 22 | 0 | 0 | 0 | 1 | 0.20606 | 15.578 |
| popularity_tags | 100 | 0.12667 | 0.13636 | 23 | 0 | 0 | 0 | 1 | 0.11122 | 25.608 |
| curator_aa_tags | 100 | 0.15444 | 0.16627 | 32 | 0 | 0 | 0 | 1 | 0.11847 | 31.874 |
| playlist_aa_tags | 100 | 0.16111 | 0.17344 | 33 | 1 | 2 | 0.00096296 | 1 | 0.15427 | 31.921 |
| latent_cosine_aa_tags | 100 | 0.15889 | 0.17105 | 31 | 0 | 0 | 0 | 1 | 0.18844 | 46.957 |
| mlp_aa_tags | 100 | 0.17556 | 0.189 | 34 | 0 | 0 | 0 | 1 | 0.16131 | 46.213 |
| transformer_aa_tags | 100 | 0.17222 | 0.18541 | 33 | 0 | 0 | 0 | 1 | 0.15399 | 46.564 |
| popularity | 500 | 0.19444 | 0.20933 | 27 | 0 | 0 | 0 | 1 | 0.0059023 | 0.72282 |
| tags_df3 | 500 | 0.20333 | 0.2189 | 39 | 2 | 3 | 0.0012222 | 0.98431 | 0.37302 | 24.027 |
| curator_aa | 500 | 0.29556 | 0.31818 | 51 | 1 | 1 | 0.00055556 | 1 | 0.073615 | 7.4223 |
| playlist_common | 500 | 0.29111 | 0.3134 | 60 | 0 | 0 | 0 | 1 | 0.23261 | 7.2921 |
| latent_cosine | 500 | 0.22444 | 0.24163 | 40 | 0 | 0 | 0 | 1 | 0.64651 | 15.782 |
| mlp | 500 | 0.25889 | 0.27871 | 50 | 0 | 0 | 0 | 1 | 0.52407 | 15.139 |
| transformer | 500 | 0.25 | 0.26914 | 46 | 0 | 0 | 0 | 1 | 0.48733 | 15.574 |
| popularity_tags | 500 | 0.26111 | 0.2811 | 51 | 0 | 0 | 0 | 1 | 0.26722 | 26.047 |
| curator_aa_tags | 500 | 0.30667 | 0.33014 | 59 | 0 | 0 | 0 | 1 | 0.28305 | 32.336 |
| playlist_aa_tags | 500 | 0.29 | 0.3122 | 59 | 1 | 2 | 0.00096296 | 1 | 0.42058 | 32.469 |
| latent_cosine_aa_tags | 500 | 0.31556 | 0.33971 | 68 | 0 | 1 | 0.00022222 | 1 | 0.48837 | 47.508 |
| mlp_aa_tags | 500 | 0.33556 | 0.36124 | 74 | 0 | 0 | 0 | 1 | 0.41957 | 46.879 |
| transformer_aa_tags | 500 | 0.33111 | 0.35646 | 71 | 0 | 0 | 0 | 1 | 0.40127 | 47.177 |
![Retrieval](recall.png)
## Training
| model | epoch | sampled_train_loss | seconds | windows_per_second |
| --- | --- | --- | --- | --- |
| mlp | 1 | 6.3547 | 2.2239 | 36046 |
| mlp | 2 | 5.8717 | 0.79994 | 1.0021e+05 |
| mlp | 3 | 5.7665 | 0.72993 | 1.0982e+05 |
| mlp | 4 | 5.7212 | 0.76808 | 1.0437e+05 |
| mlp | 5 | 5.6944 | 0.87902 | 91193 |
| mlp | 6 | 5.6753 | 0.77929 | 1.0286e+05 |
| mlp | 7 | 5.6635 | 0.77226 | 1.038e+05 |
| mlp | 8 | 5.6518 | 0.73745 | 1.087e+05 |
| mlp | 9 | 5.6434 | 0.76594 | 1.0466e+05 |
| mlp | 10 | 5.6334 | 0.75611 | 1.0602e+05 |
| transformer | 1 | 6.2478 | 3.3304 | 24070 |
| transformer | 2 | 5.8277 | 1.5738 | 50936 |
| transformer | 3 | 5.7226 | 1.5532 | 51609 |
| transformer | 4 | 5.661 | 1.5734 | 50949 |
| transformer | 5 | 5.6155 | 1.5746 | 50910 |
| transformer | 6 | 5.5764 | 1.5369 | 52158 |
| transformer | 7 | 5.5426 | 1.5677 | 51133 |
| transformer | 8 | 5.5103 | 1.6478 | 48648 |
| transformer | 9 | 5.4814 | 1.5956 | 50239 |
| transformer | 10 | 5.4497 | 1.58 | 50736 |
![Training curves](loss.png)
Exact full-catalog scoring on chosen device, CPU stable sorting and independent rank-product decoder. Three-channel fixed fusion with AA and tags tested against original two-channel controls. Local timing includes transfers and max-depth scoring/sorting; amortizes the two-slot neural score call equally across slots. SVD fit uses training catalog, retrospective metadata. No true unseen catalog support, no final test, no AWS. Single seed exploratory; do not select on training loss.
