# Data pipeline — Playlist Bridge
Reference: exact MSD identity catalog, multimodal behavioral catalog (85,051 tracks), independent metadata-only catalog (913,402 tracks), sparse behavior/tag features. P3b/P3c verify checksums, alignment and exact raw replay on the same local environment. Raw/private artifacts stay ignored.

## Representation semantics
- Popularity: unique membership per playlist; curator interactions: named curator by track counts; structural AA uses binary support.
- Transitions and skips: supplied contiguous segments; no manual gap bridging. P3d audits supplied segmentation against raw matched runs, not a silent repair.
- Neural examples: four distinct matched consecutive IDs per segment; unique-window deduplication. Many observed tracks never enter these windows.
- Content: exact MSD mapping, retrospective acoustic descriptors with explicit missingness, positive normalized Last.fm tags, training-catalog DF>=3 TF-IDF and latent SVD. Metadata-only tracks are not observed interactions.
- Chronology: original training, development, protected test. Behavior-derived features fitted on training only. P3d uses earlier 80% of original training and later internal training for exploratory evaluation.
- Candidate variants: frequency and curator/playlist weighting, matched short-context auxiliary supervision. Not adopted before evidence.
See docs/multimodal_data_contract.md, docs/mlops_architecture.md and aggregate reports. Cloud ingestion deferred until authorized deployment window.
