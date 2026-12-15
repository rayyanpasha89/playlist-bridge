# Day 11 verification
2026-12-15T05:17:00.106877+00:00

| Check | Status |
|---|---|
| data | PASSED |
| graph | PASSED |
| local_search | PENDING |
| cloud_search | PENDING |
| cloud_neptune | PENDING |
| tournament | PASSED |
| mapping_contract | PASSED |
| bulk_synthetic | PASSED |
| bulk_sample | PASSED |
| bulk_warm | PASSED |
| bulk_expanded | PASSED |

| Route | K | Hits / 900 | Both / 450 | Warm p95 ms |
|---|---|---|---|---|
| MostPop | 100 | 63 | 4 | 0.712 |
| MostPop | 500 | 175 | 27 | 0.712 |
| tag_tfidf | 100 | 102 | 24 | 24.562 |
| tag_tfidf | 500 | 183 | 39 | 24.562 |
| offline_bm25 | 100 | 65 | 25 | 9.878 |
| offline_bm25 | 500 | 74 | 29 | 9.878 |
| local_graph | 100 | 41 | 2 | 0.173 |
| local_graph | 500 | 44 | 2 | 0.173 |
| exact | 100 | 112 | 22 | 14.383 |
| exact | 500 | 233 | 50 | 14.383 |
| cosine_diagnostic | 100 | 112 | 22 | 14.409 |
| cosine_diagnostic | 500 | 233 | 50 | 14.409 |
| faiss_hnsw | 100 | 112 | 22 | 3.456 |
| faiss_hnsw | 500 | 233 | 50 | 3.456 |
| frozen_diagnostic | 100 | 163 | 36 | 47.087 |
| frozen_diagnostic | 500 | 302 | 74 | 47.087 |
| frozen_k100 | 100 | 158 | 34 | 46.846 |
| offline_bm25+exact | 100 | 111 | 31 | 25.414 |
| offline_bm25+exact | 500 | 190 | 43 | 25.414 |
| offline_bm25+local_graph | 100 | 73 | 20 | 11.737 |
| offline_bm25+local_graph | 500 | 99 | 31 | 11.737 |
| exact+local_graph | 100 | 107 | 18 | 16.161 |
| exact+local_graph | 500 | 235 | 52 | 16.161 |
| offline_bm25+exact+local_graph | 100 | 110 | 25 | 25.594 |
| offline_bm25+exact+local_graph | 500 | 208 | 48 | 25.594 |
