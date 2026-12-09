# Critical evidence dashboard review

Reviewed committed HTML at 928afd3 (nine reports, 26 embedded figures, ~2.15 MB) and supporting T14 CSV/JSON. Source markup and content inspected, not browser screenshot or print rendering. The HTML is an evidence archive, not final presentation.

## What the results establish
- High exact-ID consistency conditional on known AOTM IDs, not full raw coverage.
- Full catalog increases joint availability to 390/450, but only 52/450 joint candidate retrieval with best observed K500 method. Exact ordered bridge after full-catalog ranking not measured.
- Graph+Tags improves over legacy hybrid, but at K500 legacy is weaker than popularity and graph. Comparison to stronger controls needed.
- Positive-evidence graph mean fill 20.62% at K500, so its lower recall is confounded by candidate count. Smoothed graph includes a popularity prior.
- No isolated-track success (0/8), substantial head/tail gap, endpoint-conditioned panel biased towards popular endpoints, tags sparse/noisy and retrospective.
- Acoustic retrieval failed under tested scorers; no claim that all acoustic approaches fail.
- Reused validation and many configurations mean unadjusted intervals are exploratory. No new final test until configuration frozen.

## Dashboard issues
Alphabetical ordering obscures chronology; registry status is stale in the committed HTML (T14 was listed code ready although result present). Tables are dense, especially all 18 configurations at two budgets, and timing scopes differ across experiments. No summary linking original target metrics to achieved/pending status. Recommend chronological executive view with per-phase evidence, explicit absolute goal gap, query counts, negative results, source links and measured vs planned distinctions. Keep technical reports archived. Current registry updated in this commit; regenerated HTML awaits local execution. No visual browser/print verification claimed.

## Next action
T14b controls are deliberately limited to isolate popularity and tag contribution. Use fixed cohort/budgets and predeclared tag filter DF>=3. Compare pair-level effects and same/different-artist recovery; validate raw rejected association weights. Then freeze candidate policy or revise based on evidence, move to joint retrieval/ranking, and confirm on fresh cohort. No AWS provisioning.
