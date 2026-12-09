# Reproducible experiments

Run from repository root. Install Python 3.12, then bash scripts/setup.sh.

- Day 6 audit: .venv/bin/python -u experiments/day6_tradeoffs.py
- EDA + local retrieval: .venv/bin/python -u -m experiments.retrieval_tournament --catalog 2500
- Expanded catalog: .venv/bin/python -u -m experiments.retrieval_tournament --catalog 10000

The two retrieval runs condition on different eligible endpoint populations, so compare methods within each run; cross-catalog gains require a fixed common query panel (planned). The local tournament uses artist/title text from training playlists only; it is not the full MSD metadata pipeline and is not OpenSearch or Neptune. Raw source, private credentials and local arrays must never be committed. Commit only reviewed aggregate output files under experiments/results/. A SUCCESS line means the process finished, not that its hypothesis was confirmed.

The historical Day 6 test panel is already exposed; select new settings on validation and establish a new untouched confirmation cohort before final claims. Never report unobserved results as measured.

See registry.csv for the complete planned experiment backlog and docs/research_journal.md for the evidence protocol.
