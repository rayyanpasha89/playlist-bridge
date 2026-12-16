# Day 12 and Day 13 retrospective

## Day 12 · Candidate generation

**Surprise.** ANN agreed with the exact search on 99.90% of K100 neighbour membership but recovered only 112/900 historical targets. Three-channel RRF fell to 107 despite exclusive hits in every channel at K500. Engineering fidelity and recommendation utility are separate outcomes.

**Blocker.** Live requests were interrupted at 1,922 completed entries. The recovered ledger supplied every unique key. Future collectors bind the ledger to the index, catalog, cohort and source version before allowing resume. The interrupted collector predates that extra binding.

**Guardrail.** Keep complete two-position queries together and include 64 ineligible targets. Compare catalog coverage and underfill as well as recall. Including the 723 underfilled direct-edge slots prevents a misleading graph-only comparison.

**Next.** Measure transfer overhead near the search service. Retain fixed pools before investigating channel weighting or retrieval depth on a new cohort.

## Day 13 · Ranking and reranking

**Surprise.** Top-ten recovery improved while exposure concentrated. All original endpoints were supported enough to use the blend. An additional 50 low-support requests exercised the missing branch.

**Blocker.** The old tree learned on a different candidate process. Reusing its weights for transfer was informative but regressed. The separate logistic model used 400 naturally occurring positives among 300,000 prefix candidates. The proxy lexical engine and exact neural search are sources of training and serving skew.

**Guardrail.** Both scorecards share a hash of all ordered pools. Report the 31 raw position hits and 29 distinct pair-decoded position hits separately. Keep the three-way candidates unchanged even when ANN alone recovered more. No winner selection using the protected panel.

**Next.** Measure listener preference and exposure on an independently defined cohort. Confirm deployment timing, failure rates and the cost of operating inside the VPC before calling a demo production-ready.
