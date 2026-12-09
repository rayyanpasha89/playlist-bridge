# T16a — Graph export integrity
Rayyan Pasha · local snapshot; no AWS ingestion
## Vertex counts
| label | count |
| --- | --- |
| Artist | 13126 |
| Curator | 11916 |
| Tag | 65629 |
| Track | 85051 |
## Edge counts
| label | count |
| --- | --- |
| HAS_TAG | 1803185 |
| NEXT_TRACK | 290087 |
| PERFORMED_BY | 84758 |
| SELECTED | 541138 |
| SKIP_TRACK | 149148 |
## Files and checksums
| file | bytes | sha256 |
| --- | --- | --- |
| e_HAS_TAG.csv | 214333990 | 319ee999d71f7974d9c44dfc9f1ff5e0ebe9edc0afa83f6889742eb49d8dd935 |
| e_NEXT_TRACK.csv | 18454502 | ec7f733e124133f9b9428abb414ddf0814517063c6e13d7efa052fe8bebbca8b |
| e_PERFORMED_BY.csv | 10583673 | f2deb0e06bfe67d43fe026ef49198168c7614182c924197dc53b0a4effb47fb7 |
| e_SELECTED.csv | 32357305 | 19328f09b631f1eb78d078bbebf34a0bf240f9b4cd2b4630a189bc299f628b53 |
| e_SKIP_TRACK.csv | 9434402 | c930e652d8667055e0c4223a0b6882ca07dea9055d86262b91ab4c384cea622e |
| v_Artist.csv | 1036966 | 992db576338ef2859aa2b954ac1c277e58c34cc4cbd4a84a9529251c716d0b78 |
| v_Curator.csv | 262164 | 6e6c40bb00a698df5cc0d71f0f86e1711cc074e94613973e5f7245c588ec0843 |
| v_Tag.csv | 4987816 | b0127b8cf6694baaf4f416ed13deebebae44e13fbac3e4459d714acfda643c0a |
| v_Track.csv | 1885347 | fb181b99ac881a455914dbd496e96708f5e4292c52bb9f84dfd56546110249e1 |
All edge endpoints validated locally; 6 private parity fixtures generated. Total CSV bytes: 293,336,165.
Snapshot-local track and curator indexes, hashed artist/tag keys; numeric properties only. No raw curator names, titles, tag text, or raw playlist records. Hashing/pseudonymization does not guarantee anonymity. Private source-derived data still requires permission for cloud upload. No playlist/position layer in this initial aggregated graph.
Only csv/ is loader input; manifest and fixtures stay outside that directory. No AWS access, cloud load, or cloud parity claimed.
