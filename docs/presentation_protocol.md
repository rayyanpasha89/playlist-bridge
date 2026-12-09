# Presentation and evidence protocol

The final defense is an evidence-driven story, not a model leaderboard alone.

## Build the evidence pack

From the repo root, after local experiments finish:

    .venv/bin/python -m experiments.dashboard
    open experiments/presentation/index.html

The HTML is self-contained, with embedded PNGs, tables and the experiment registry. Individual run directories also contain REPORT.md and standalone charts. Use the browser print dialog for PDF if needed.

## Presentation sequence

1. Problem: two fixed endpoint tracks; predict the ordered middle pair.
2. EDA: popularity tail, interaction density, missing metadata, catalog eligibility and graph support.
3. Baselines: random, MostPop, opener-only and both-endpoint retrieval.
4. Retrieval: compare recall at equal candidate budgets; show paired intervals and latency.
5. Ranking: compare model quality, coverage, exposure and cost at identical retrieval settings.
6. Reranking: explain diversity and exposure trade-offs; use validation for parameter decisions.
7. Scaling: separate analytical storage, measured scoring kernels, synthetic workloads and actual deployed latency.
8. Error analysis: inspect misses, cold-start cohorts and controlled ablations; document inconclusive findings.
9. Decision log: what was retained, rejected or deferred, with measured justification.
10. Live app: demonstrate real recommendations and evidence-based explanations once connected.

For each research question, present hypothesis, control, challenger, measured change, uncertainty, interpretation, limitations, decision and next experiment. Automated findings identify descriptive results only; the researcher must supply the causal interpretation after inspecting the evidence. Do not invent failure explanations.

The dashboard currently supports Day 6 audit and offline retrieval runs. Add reporting adapters as each later experiment is implemented. Actual AWS measurements, true cold-start cohorts, bandit simulations, ablations and recommendation-case visualizations remain future work. Do not imply that planned experiments have completed.

## Curated findings for final slides

Maintain [presentation_discoveries.md](presentation_discoveries.md) after each result review, with claim, numbers, denominator, visual concept, caveat and evidence. Include the strongest negative results and decisions, not just successes. The dashboard includes this curated section before technical reports; final slide selection remains separate.
