# EDA and candidate retrieval — validation report
Rayyan Pasha · Playlist Bridge

## Data audit
Catalog: 2,500; training catalog universe: 85,051; curators: 10,763.
Interaction density: 0.718%; hidden positions inside catalog: 45.22%.
Directed edges: 54,915; tracks missing metadata: 0.
Code: `2ffea1ae22d964dcdcdea6c229ab9ba1e3016392`; source hash: `bafd7329784201d874be6b4f440d832b243d011dc6f1d51f99a78b7465e4c83b`.
![Long tail](popularity.png)

## Candidate retrieval comparison
| method | candidate_budget | queries | recall | candidate_coverage | p50_ms | p95_ms | p99_ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| random | 100 | 450 | 0.021111 | 1 | 0.23504 | 0.2605 | 0.28175 |
| popularity | 100 | 450 | 0.07 | 0.0408 | 0.01927 | 0.021334 | 0.023677 |
| opener | 100 | 450 | 0.072222 | 0.9772 | 0.062062 | 0.075364 | 0.081605 |
| graph | 100 | 450 | 0.082222 | 0.9976 | 0.097229 | 0.11111 | 0.11569 |
| tfidf | 100 | 450 | 0.074444 | 0.932 | 0.30906 | 0.3762 | 0.40348 |
| bm25 | 100 | 450 | 0.076667 | 0.9364 | 0.29846 | 0.35774 | 0.3799 |
| tfidf+bm25 | 100 | 450 | 0.076667 | 0.9336 | 0.7244 | 0.84285 | 0.87969 |
| graph+tfidf | 100 | 450 | 0.1 | 0.9972 | 0.48506 | 0.55403 | 0.57877 |
| graph+bm25 | 100 | 450 | 0.1 | 0.9972 | 0.48633 | 0.54919 | 0.58081 |
| graph+tfidf+bm25 | 100 | 450 | 0.085556 | 0.9748 | 0.82596 | 0.94965 | 0.98794 |
![Recall comparison](retrieval_recall.png)

## Paired changes versus opener-only
| method | reference | delta | ci_low | ci_high |
| --- | --- | --- | --- | --- |
| random | opener | -0.051111 | -0.072222 | -0.033333 |
| popularity | opener | -0.0022222 | -0.014444 | 0.01 |
| opener | opener | 0 | 0 | 0 |
| graph | opener | 0.01 | -0.0022222 | 0.022222 |
| tfidf | opener | 0.0022222 | -0.018889 | 0.022222 |
| bm25 | opener | 0.0044444 | -0.017778 | 0.025556 |
| tfidf+bm25 | opener | 0.0044444 | -0.016667 | 0.025556 |
| graph+tfidf | opener | 0.027778 | 0.01 | 0.046667 |
| graph+bm25 | opener | 0.027778 | 0.01 | 0.046139 |
| graph+tfidf+bm25 | opener | 0.013333 | -0.0066667 | 0.033333 |

![Recall-latency trade-off](recall_latency.png)

## Findings
- Highest observed validation recall: **graph+tfidf** (10.00%), local p95 0.554 ms.
- A positive point estimate is not conclusive when its paired interval spans zero.
- Compare methods on identical candidate budgets and query panels; larger catalogs need a common cohort for cross-catalog conclusions.
- Exact local lexical/graph search is not a deployed OpenSearch/Neptune measurement.
- Next decision: inspect channel complementarity and catalog misses before selecting a retrieval strategy.
