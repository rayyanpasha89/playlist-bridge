"use strict";
// Aggregate research cards from deployment.studio.evidence.cards()
const findings = [
  {
    "group": "Pipeline",
    "stage": "Data preparation · EXP-72",
    "title": "What went into the catalog?",
    "scope": "Art of the Mix supplied 101,343 playlists. We split them by time and used the oldest 70,940 for training. The Million Song Dataset identifies recordings. Last.fm adds descriptive tags.",
    "bars": [
      [
        "Training playlists",
        70940,
        "70,940"
      ],
      [
        "Validation playlists",
        15201,
        "15,201"
      ],
      [
        "Test playlists",
        15202,
        "15,202"
      ]
    ],
    "note": "Only 622,152 of 1,393,651 training positions had song IDs. Unknowns break the sequence. That left 80,161 distinct four-song windows. Tags and metadata were collected retrospectively."
  },
  {
    "group": "Pipeline",
    "stage": "Stage 1 · EXP-79 & 80",
    "title": "Which searches found the missing songs?",
    "scope": "We hid the two middle songs in 450 playlists and kept 100 candidates per gap. The bars count correct positions out of 900 in the recorded classroom comparison.",
    "bars": [
      [
        "Vector search",
        112,
        "112"
      ],
      [
        "Three-way fusion",
        107,
        "107"
      ]
    ],
    "note": "Adding word search and graph neighbors lost 38 hits and gained 33. Fusion kept both songs on 24 playlists. Studio’s Balanced mode uses a different local search."
  },
  {
    "group": "Pipeline",
    "stage": "Stage 2 · EXP-81 & 116",
    "title": "Did ranking move good candidates higher?",
    "scope": "Top-ten hits across the same 900 positions. The 90,000 candidate entries stayed fixed. The blend combines five signals. The transfer trial applied a tree model where it had evidence.",
    "bars": [
      [
        "Raw fusion",
        31,
        "31"
      ],
      [
        "Blend",
        41,
        "41"
      ],
      [
        "Tree transfer",
        41,
        "41"
      ]
    ],
    "note": "The blend reached 0.02465 NDCG@10. This score gives more credit to earlier hits. The gain was uncertain, with a 95% interval from -0.00227 to +0.00994."
  },
  {
    "group": "Pipeline",
    "stage": "Stage 3 · EXP-111",
    "title": "How often did a match reach the screen?",
    "scope": "Playlists with at least one correct song in the right position among five rows, out of the original 450. Repeated songs count once per position.",
    "bars": [
      [
        "Basic pairing",
        17,
        "17"
      ],
      [
        "Blend",
        19,
        "19"
      ],
      [
        "Blend + variety",
        18,
        "18"
      ]
    ],
    "note": "Artist diversity rose from 0.464 to 0.640 after reranking. Only 5 complete historical pairs reached the shortlist. None reached the screen."
  },
  {
    "group": "Models",
    "stage": "Development · EXP-84, 85 & 103",
    "title": "What changed with Deep search?",
    "scope": "Recall@100 across a separate 2,000 playlists and 4,000 hidden positions. Both methods kept 100 candidates per gap.",
    "bars": [
      [
        "Frozen reference",
        0.118,
        "11.80%"
      ],
      [
        "Deep search",
        0.1595,
        "15.95%"
      ]
    ],
    "note": "Gain of 4.15 percentage points. The 95% interval was 3.17 to 5.24 points after grouping by creator. Only four complete pairs made the first five. Listener preferences remain unknown."
  },
  {
    "group": "Models",
    "stage": "Word counts · EXP-114 & 115",
    "title": "Did lyrics help?",
    "scope": "Correct positions at 100 out of 2,644 in an earlier training check. We added lyric features, playlist walks or both to a tree model. All four used the same candidate songs.",
    "bars": [
      [
        "Control",
        437,
        "437"
      ],
      [
        "With lyrics",
        436,
        "436"
      ],
      [
        "With walks",
        450,
        "450"
      ],
      [
        "With both",
        455,
        "455"
      ]
    ],
    "note": "Academic word counts matched 35,102 of 74,520 earlier songs. With both features, top-ten hits fell from 111 to 103. Studio uses no lyrics."
  },
  {
    "group": "Models",
    "stage": "Full-list prediction · EXP-117",
    "title": "Did a neural ranker do better?",
    "scope": "NDCG@10 on the same 1,322 training checks with a stronger baseline. Three neural runs learned to rank a song against all the alternatives for its gap.",
    "bars": [
      [
        "Context tree",
        0.025183731785969915,
        "0.02518"
      ],
      [
        "Neural ensemble",
        0.02487360115245505,
        "0.02487"
      ]
    ],
    "note": "The ensemble recovered seven extra positions at 100. Its early ranking score was slightly lower and the interval for the difference included zero. We kept the existing models."
  },
  {
    "group": "Outcomes",
    "stage": "Shared history · EXP-118",
    "title": "Why show playlist overlap?",
    "scope": "Deep search Recall@100 on the same 2,000 development playlists. Only 220 had endpoints that appeared together anywhere in training.",
    "bars": [
      [
        "Appeared together",
        0.35909090909090907,
        "35.91%"
      ],
      [
        "Never together",
        0.1348314606741573,
        "13.48%"
      ]
    ],
    "note": "Those songs were also more popular and more often by the same artist. Overlap describes the data. It cannot predict whether you will enjoy this mix."
  },
  {
    "group": "Outcomes",
    "stage": "No repeats · EXP-119",
    "title": "What if each of the ten picks is different?",
    "scope": "Playlists with at least one correctly placed song in five rows. This comparison uses only the first 1,000 Deep search cases.",
    "bars": [
      [
        "Deep search",
        40,
        "40"
      ],
      [
        "No repeats",
        55,
        "55"
      ]
    ],
    "note": "Keeping the first pair and avoiding repeats gained 19 playlists and lost 4. Exact pairs dropped from two to one. Choose this option for variety."
  },
  {
    "group": "Outcomes",
    "stage": "Frozen release · EXP-70",
    "title": "What held up on later playlists?",
    "scope": "Recall@100 on 2,000 hidden positions from a separate, later period. Only the frozen reference and its controls have this evaluation.",
    "bars": [
      [
        "Opening only",
        0.0305,
        "3.05%"
      ],
      [
        "Creators + tags",
        0.091,
        "9.10%"
      ],
      [
        "Frozen reference",
        0.0995,
        "9.95%"
      ]
    ],
    "note": "All 513 songs outside the warm catalog counted as misses. No complete pair was recovered in five rows across 1,000 playlists. These results do not measure Studio or listener enjoyment."
  }
];
