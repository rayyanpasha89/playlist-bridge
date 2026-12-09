# Data foundation gate (2026-12-09)

## Verified
- AOTM checksummed, chronological training boundary, sequence reconstruction matches provided segments.
- MSD SQLite and mapping each scanned 1,000,000 rows; strict cross-source agreement 84,758/85,051 known IDs.
- Name recovery rejected for now because potential gain is small and identity agreement imperfect.
- Failure funnel isolated catalog and retrieval loss; no exact bridge at depth 10–100 in retrieval-only diagnostic.

## Next diagnostic (no model changes)
Run experiments.data_quality with the existing local strict catalog. It measures full training-catalog availability versus 10k truncation; raw artist-name frequency and playlist-length missingness; usable sequence counts; metadata coverage by popularity; directed graph connectivity and hub concentration. Its fixed endpoint cohort should contain the same validation windows as earlier runs; encoding differs when formerly excluded targets become known, so panel hashes are not expected to match across catalog sizes. Compare query count and 10k availability against the foundation run. No test split used.

## Acceptance and decisions
1. Raw identity mapping: preserve breaks; do not conflate missing song IDs with missing MSD metadata.
2. Catalog: report single-position and joint availability separately; retain full behavior catalog as candidate-universe reference, do not drop 293 ambiguous metadata IDs from behavioral signals just to simplify joins.
3. Missingness: inspect group denominators before drawing conclusions; frequency of raw artist-name strings is not actual artist popularity.
4. Metadata: inspect locally present Last.fm/HDF5 files and exact schemas; use tags and acoustic attributes only if actually present and validated. No fake feature values.
5. Evaluation: endpoint-conditioned panel is selection-biased towards head songs; build separate cold-start and broader endpoint cohorts before final confirmation. Retrospective metadata must be labeled.
6. AWS stays on hold; no new services until data export and quality gate are reviewed.

Report actual aggregate outputs only. Raw files and strict catalog remain gitignored. Preserve the original charter and earlier results.
