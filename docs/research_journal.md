# Research journal and decision protocol

Owner: Rayyan Pasha. Approved project: recommend ordered middle tracks given opening and destination songs.

For every run retain code commit, data checksum, split, seed, parameters, model objective, metric definitions, timing scope, hardware class and result files. Record the original hypothesis, evidence, alternative explanations, limitations, decision and next experiment. A negative or inconclusive result is a valid finding. Never invent a reason for a model failure; test the suspected cause with a controlled comparison.

Status vocabulary: planned = not implemented; code ready = written but not yet executed by the student; pilot = saved historical notebook output; verified = local execution with committed artifacts reviewed. Cloud metrics must be measured on the actual deployment.

Immediate sequence: reproduce Day 6 and gather trade-off evidence; inspect EDA; compare local retrieval under common candidate budgets; expand catalog and freeze a common query cohort; modularize ranking and compare additional models; add real cloud retrieval and reranking; evaluate cold start and exploration; deploy and benchmark. Explicit-rating methods belong in a separate MovieLens experiment unless an appropriate rating signal exists.

Before a public push, inspect git diff --cached and ensure only aggregate results, source code and approved documentation are included. Do not publish raw playlists, curator names, AWS credentials, local paths containing private data, or personal feedback logs.

## Decision 001: current pilot constraints

Day 6 notebook records NDCG@10 0.0192 for shrunk ItemKNN, 0.0191 for implicit ALS, and 0.0186 for BPR. Candidate recall rose from 0.069 to 0.077, but the paired interval includes zero. Only 38.8% of hidden test positions were inside the pilot catalog. These are historical notebook results, not a new execution. Retrieval and catalog eligibility deserve investigation before assuming a more complex ranker is needed.

## Guardrails

The existing charter requires +5 percentage points candidate recall, +0.01 NDCG versus the stronger basic baseline, coverage at least 5%, Gini reduction at least 0.02, ILD gain at least 0.05 and loss in NDCG no greater than 0.01; deployed warm p95 below 150 ms. Report displayed top-five pair exposure separately from position-level ranking exposure. Inverse popularity scaling is not causal IPS. Never use test results for hyperparameter selection.
