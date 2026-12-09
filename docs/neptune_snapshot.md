# Neptune snapshot pb1 — local preparation

Use Gremlin CSV vertex and edge files, per AWS https://docs.aws.amazon.com/neptune/latest/userguide/bulk-load-tutorial-format-gremlin.html . This format is queryable using Gremlin and openCypher. No cloud provisioning in this task.

- Track: snapshot-local catalog row ID, training playlist_count.
- Curator: snapshot-local interaction row ID, no name or raw ID.
- Artist, Tag: SHA256-derived IDs, no names/text; tag vocabulary DF>=3.
- NEXT_TRACK/SKIP_TRACK: observed training counts, directed.
- SELECTED: curator→track count of training playlists containing track (binary presence for AA).
- PERFORMED_BY: strict artist relation, weight 1.
- HAS_TAG: positive Last.fm tag weight, retrospective.
- No playlist/position nodes in pb1: aggregate graph matches evaluated retrieval. Preserve sequence export as separate later extension if required.
- Export namespaced IDs tied to catalog and code hashes; not global IDs. Use fresh private namespace/cluster, never append incompatible snapshots.
- Verify source terms and course permission prior to uploading even pseudonymous graph. Do not share raw user names or identifiers. Keep files under ignored data/processed.

## Parity workload
Local fixture uses six anchors spanning popularity. NEXT_TRACK top20 ordered by descending count then ascending track ID. AA single-anchor: sum 1/log(distinct track count) across shared curators of degree >1; exclude anchor; sort descending score then ascending track ID. No cloud comparison yet. Later run equivalent Gremlin and openCypher read queries inside approved VPC, verify exact direct results and AA scores with floating tolerance (ties at top20 boundary require tolerant handling), record actual response times. Do not treat single-anchor parity as two-endpoint model performance.

## Gate
Run export; verify counts and file sizes. Before provisioning review scope, region, credits, IAM/network access, approved private S3 prefix, shutdown/delete procedure and budget. Use intended profile default and ap-south-1 only after checking identity locally; never use other profiles or buckets. Budget alarms are not hard spending caps. No AWS action authorized by this document.
