# Would a playlist editor benefit from Playlist Bridge?

**Decision for a product team.** Try a private editor workflow with creators who already choose the start and end of a mix. Keep them in control of the middle two songs. The current prototype justifies usability testing. A paid launch would require music and data rights, evidence of incremental saves, a credible value per save and measured operating costs.

## User, buyer and evidence

The user is a playlist creator trying to connect two tracks without repeatedly leaving the editor to search. A possible buyer is a music platform or an editorial tools team. The integration would return editable track IDs to a licensed catalog. The local prototype exports a text list only. It contains no playback, account integration, billing or user study results.

| Product decision | What we know | What we need to learn |
|---|---|---|
| Search more broadly | Deep search found 638 versus 472 historical positions out of 4,000. | Whether reduced manual search translates into completed mixes. |
| Offer more choices | No repeats showed ten different tracks on all 1,000 archived displays. Exact pairs fell from two to one. | Whether variety helps creators choose or makes decisions slower. |
| Explain suggestions | The client can show additive scores, matching tags and observed transitions. | Whether people understand the reason, trust it and correct poor suggestions. |
| Deploy | All six local routes reached five choices under the Day 14 p95 budget. An earlier remote search and local graph profile missed its budget. | Licensed coverage of a current catalog, production latency, errors, capacity and all-in cost. |

## Editable break-even example

Open **[How it works](http://127.0.0.1:8506/#evidence) → Would this pay for itself?** Values in the calculator are assumptions. The underlying equation is monthly eligible sessions × absolute lift in save probability × value per additional saving session − incremental monthly cost. Count a session once. Use incremental contribution after variable costs, excluding any expenses already included in monthly cost. A save by itself is not revenue. A platform would need a measured link to retained subscriptions or demonstrable editorial labor savings.

For **10,000 eligible sessions**, an assumed **₹5 contribution** per extra saving session and **₹1,000 monthly costs**, break-even requires 200 extra saving sessions. That is an absolute two-percentage-point lift, for example from 10% to 12%. A one-point lift would lose ₹500 per month. A three-point lift would yield ₹500. None of these values is observed. If the baseline already exceeds 98%, a two-point lift is impossible. Include hosting, licensed data, catalog mapping, engineering, support and monitoring when estimating actual cost.

## What would count as evidence?

1. **Usability first.** After permission and informed consent, observe whether a creator can choose endpoints, find an explanation, change a song and save without help. Record failed actions and reasons for abandoning a mix. The [separate blinded study](listener_study.md) addresses perceived musical fit. Zero responses are available. Neither exercise estimates commercial value.
2. **Define a prospective test.** Register a comparison of the existing editor versus the same editor with optional bridge suggestions. Keep the catalog, manual search and other controls consistent. Randomize creators once before rendering, using their first eligible session as the primary observation. Eligibility requires two different supported endpoints and consent, established before assignment. Disclose the share of unsupported attempts separately. Avoid model selection based on the trial.
3. **Measure a save.** Primary outcome is a persisted playlist containing the two chosen endpoints and two distinct intermediate tracks within 30 minutes of the first eligible request. Include manual completions in both arms, edited results, timeouts, fallbacks and abandonments. Report the difference in the proportion of assigned creators with a confirmed save and a two-sided 95% interval. A download request is not proof that the user kept a playlist.
4. **Watch for harm.** Track time to completion including censored failures, error and fallback rates, p95, removals, repeat usage, catalog coverage and artist exposure. Predefine acceptable regressions and a fixed stopping rule before collection. Keep device diagnostics separate from production events. Consent withdrawal and retention policy need approval. The local opt-in JSONL has no durable creator assignment or cross-session outcome linkage.
5. **Check feasibility.** An illustrative independent two-proportion calculation for 10% versus 12%, 80% power, two-sided 5% significance and equal arms gives about **3,841 independent creators per arm**. Using unrounded normal quantiles, round up the value of `(z(.975) × √(2 × .11 × .89) + z(.8) × √(.10 × .90 + .12 × .88))² / .02²`. This detects a difference from zero. To show the lower confidence bound exceeds a two-point break-even threshold, plan for a larger expected effect or a larger study against that threshold. Recalculate after obtaining a real baseline, allowing for missing outcomes and dependence.
6. **Rollout gate.** Require independently confirmed value above actual costs, a reliable current-catalog mapping, approved rights, healthy operational guardrails and a rollback path to the existing editor. The [private deployment gate](deployment_window_runbook.md#joint-profile-approval-boundary) stays closed. No experiment assignment, cloud action or customer collection is authorized by this proposal.
