# Day 11 retrospective · Rayyan Pasha

**Biggest data surprise.** Of 85,051 warm items, 260 learned vectors stayed below unit length. They have strict metadata, yet all lost every tag at DF3 and each belongs to a playlist component containing at most three songs. PyTorch's normalization floor preserved tiny magnitudes. Switching to cosine would amplify the median affected vector by 18.67×. [Measured evidence](../experiments/results/day11_stage1_v1/norms.json)

**Hardest engineering and AWS blocker.** A service-compatible metric must preserve the frozen score even at near-zero norms. The other dependency is access to the shared environment. The Mac refused TCP connections on loopback port 9200 before HTTP. Neptune requires in-VPC execution. Folder access does not assign index, graph and S3 prefixes. A later authenticated check confirmed OpenSearch 2.19.0. Reading the student role definition returned HTTP 403, and the Workbench was stopped. Exact permissions, quotas and approved transfer scope remain open.

**Most valuable guardrail.** The initial unit-norm assertion stopped ingestion. Comparing each projection with the original scorer explained the exception and exposed the danger of automatic normalization. The revised contract checks finiteness, nonzero magnitude, projection coverage, the observed norm profile and exact scoring. The raw-gap check independently protects sequence provenance.

**Next retrieval and ranking action.** At the next authorized session, start with synthetic counts, known hits and bounded paths. Advance to the complete-playlist sample after these pass. Compare warm service recall, underfill and latency against local controls before sending candidates to the existing independent decoder. Keep missing cold targets in the denominator. Further ranking experiments require a separate protocol and independent evaluation.

## December 16 follow-up

The owner subsequently confirmed the three independent prefixes and the classroom transfer scope. The Workbench was started under classroom coverage. Typed GraphSON required a strict decoder before submission. Receipt-based recovery let the first warm job finish after the monitoring timeout without a second load. Warm OpenSearch and Neptune scoped counts were verified. Smoke client latency missed 20 ms. The next engineering question is request time on an approved private host, with no change to the frozen reference. [Sprint evidence](../experiments/results/sprint6_v1/REPORT.md)
