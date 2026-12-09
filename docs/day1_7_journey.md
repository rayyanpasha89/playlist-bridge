# Day 1–7 research journey and initial charter alignment

Original scope (recovered draft and charter): recommend two ordered intermediate tracks between given endpoints; five alternatives; explain transitions; Art of the Mix and Million Song metadata; OpenSearch/Neptune, Cornac, MMR, valid logged IPS, Streamlit EC2. Preserve the signed-off KPI targets. No requirement is silently removed.

| Day | Research question | Evidence | Interpretation / next steps |
|---|---|---|---|
| 1 | What is the simplest useful baseline? | EDA, random/MostPop/opener, fixed cohorts | Long tail, missing mappings, sparsity; compare candidate recall rather than fabricate ratings |
| 2 | Does content add information? | TF-IDF/BM25, graph/text overlap, positive-match ablation | Compare unique hits, missing metadata and future semantic embeddings |
| 3 | Can two-stage retrieval solve the recall bottleneck? | Fixed catalog cohort, candidate-budget curves and paired intervals | Local results only; OpenSearch HNSW/RRF and Neptune are required deployment followups |
| 4 | Does collaborative similarity add ranking quality? | UserKNN endpoint proxy, ItemKNN shrinkage grid, fixed candidate pools | Clustering/nprobe and Pearson/centering applicability still pending |
| 5 | Can we improve displayed exposure? | Gini, coverage, ILD, novelty, MMR/pop scaling sweep and synthetic bandits | Actual propensity logging required before IPS policy evaluation; simulation cannot prove live rewards |
| 6 | Does factorization justify complexity? | SVD, ALS, BPR, factor sizes, norm audit, storage and local scoring | Explicit FunkSVD/PMF/GlobalMean/RMSE require real ratings; SVT spectral energy and multi-seed tuning pending |
| 7 | Which hybrid is justified? | Fixed-pool RRF/min-max/z-score alpha sweep | Residual peeling and FM require a defined implicit objective; semantic embeddings and true cold start pending |

Run the new comparison extension after setup:

    .venv/bin/python -u -m experiments.sprint_journey
    .venv/bin/python -m experiments.dashboard

The runner generates a chronological report and charts. All runs use the existing validation panel for development; do not report best validation configurations as final test results. Each experiment should ultimately have its own hypothesis, comparator, measured output, uncertainty, diagnosis, decision, limitations and next step. Preserve negative results and label hypotheses as hypotheses.

## Final presentation narrative

Start from the original email, then present data limitations, simple baseline, successive retrieval changes, the unexpected redundancy result, ranking comparisons, diversity trade-offs, compute costs, cold-start/exploration limitations, chosen architecture and deployment evidence. The audience does not need every grid row; retain full tables and logs in the appendix/repository. Select figures on relevance to the research question, not whether the result is positive.
