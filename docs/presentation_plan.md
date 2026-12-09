# Capstone presentation evidence plan

Every claim must point to a run directory, code commit, dataset checksum and plot or table. The story is a sequence of decisions, not a leaderboard of increasingly complex algorithms.

| Story | Evidence to generate | Interpretation |
|---|---|---|
| Data quality and long tail | EDA audit, sparsity, missing metadata, popularity curve | Explain why catalog and cold-start constraints matter |
| Establish baselines | Random, popularity, opener-only, dual-endpoint retrieval | Does destination information improve recall? |
| Compare retrieval channels | TF-IDF, BM25, graph and RRF; paired intervals | Determine which signals complement one another |
| Ranking tournament | ItemKNN, SVD, WMF/ALS, BPR; NDCG/ordered hit | Compare simplicity and quality; don't confuse a tie with a win |
| Scaling | Storage projections, score-only latency, local end-to-end timing | Separate projected memory, synthetic workload and real service metrics |
| Bias and diversity | Coverage/Gini, novelty, ILD, MMR/popularity sweep | Show guardrails and failed hypotheses |
| Hybrid and cold start | Score normalization, alpha sweep, fallback, folding-in | Compare warm and actual cold cohorts |
| Cloud and feedback | Actual OpenSearch/Neptune timings, EC2 p95, logged propensities | Verify deployment, not just local simulations |

For each experiment present: question, hypothesis, controlled setup, observed result, uncertainty, limitations, decision and next test. If a hypothesis fails, show the negative result and test alternative explanations. No claims of causal IPS without real logging propensities. Never use the same exposed test panel to tune models.

After each successful run generate REPORT.md with `python -m experiments.report <run-directory>`. Reports and figures are generated from measured aggregate artifacts, not example numbers. Review them before using them in slides. Later, a curated final deck can pull the strongest evidence from reviewed reports.
