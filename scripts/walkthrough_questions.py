"""Presenter prompts and optional answers. Only public sources and loopback links."""

from dataclasses import dataclass

from scripts.presenter_guide import (
    DEMO,
    EX77,
    EX78,
    EX79,
    EX81,
    EX83,
    LOCAL,
    REVIEW,
    G,
)

FINDER = 17
AUDIT = G + "docs/day11_data_report.md"
MODEL = G + "docs/model_card_warm_v1.md"
NEURAL = G + "experiments/results/masked_bridge_full_q450_e10_s86_mps_b512/REPORT.md"
DISCOVERIES = G + "docs/presentation_discoveries.md"
NEW = REVIEW + "New%20experiments"
RANK = REVIEW + "Stage%202"


@dataclass(frozen=True)
class Topic:
    keywords: str
    title: str
    back: int
    proof: tuple[tuple[str, str | int], ...]
    qa: tuple[tuple[str, str], ...]


# Demo page -> further answers, likely interruption, one short spoken reply.
PROMPTS = {
    3: (
        18,
        "Which model is this?",
        "This is my local hybrid. A small neural network and playlist links find songs. Five clues help rank them. I then vary the artists.",
    ),
    4: (
        35,
        "Does cold start mean brand-new music?",
        "Here it means a new listener. The words are new input. The songs I suggest still come from my known catalog.",
    ),
    5: (
        19,
        "Where did your labels come from?",
        "People chose the order of these playlists. I hide the middle two songs and use the original order as the answer.",
    ),
    6: (
        20,
        "Why avoid a random split?",
        "A newer playlist could teach me what came next in an older one. I train on the past and check on later whole playlists.",
    ),
    7: (
        25,
        "Why use both words and vectors?",
        "Words help me find the artist I typed. A vector can suggest a different artist with similar playlist patterns, even without matching words.",
    ),
    8: (
        26,
        "Does an arrow prove a song sounds good next?",
        "It only says someone put the songs in that order. I use that as one clue. An unseen transition can still work.",
    ),
    10: (
        27,
        "Why combine lists if one did better?",
        "I tested whether the sources filled each other’s gaps. They found different songs, but the combined top 100 lost five hits overall.",
    ),
    11: (
        29,
        "Is 0.00456 the chance of a correct answer?",
        "It’s 41 hits in 9,000 guesses. If you count the 900 gaps instead, 4.56 percent had the right song somewhere in their top ten.",
    ),
    12: (
        30,
        "Why give up any accuracy for variety?",
        "Five similar pairs give the listener little choice. I measured more variety and a small drop in ranking quality. I still need listener feedback.",
    ),
    13: (
        33,
        "Are both AWS services running behind this app?",
        "This demo runs on my Mac. I verified each AWS service separately. I haven’t timed a single app using both together in AWS.",
    ),
    14: (
        32,
        "Why keep the improved model separate?",
        "It found more individual songs on two validation samples. Only four complete pairs reached the top five across 2,000 playlists.",
    ),
    15: (
        31,
        "What would you fix first?",
        "I’d work on finding both songs together, especially across artists. Once either song is missing, no final sorting rule can bring it back.",
    ),
    16: (
        23,
        "Why the MLP over a Transformer?",
        "The Transformer did slightly better alone. In the full blend with creators and tags, the smaller MLP found three more songs out of 900.",
    ),
}


TOPICS = {
    18: Topic(
        "MLP, hybrid, which app?",
        "Which model am I showing?",
        3,
        (("Reference", DEMO), ("Model card", MODEL)),
        (
            (
                "Give me the answer in one sentence.",
                "My known-song demo combines a small neural network with playlist links, scores the suggestions using five clues and picks five varied pairs.",
            ),
            (
                "What does hybrid mean? Why three stages?",
                "Hybrid means I combine different kinds of evidence. First I find possible songs. Then I spend more effort sorting a short list. Finally I choose pairs that give the listener some variety.",
            ),
            (
                "What exactly runs when you click Build five bridges on 8505?",
                "My Mac scores songs with a multilayer perceptron, or MLP, and checks nearby songs in a local graph. I combine their ranks, keep 100 per gap, apply the five clues and form pairs.",
            ),
            (
                "What is warm-v1 in the Reference tab on 8501?",
                "It’s the version I locked before the later test. It combines the MLP, shared creators and tags by rank. It goes straight to pairs and artist variety. It skips the five-clue step.",
            ),
            (
                "Where do the AWS results come from?",
                "The Stage 1 table on 8502 combines saved OpenSearch word and vector results with a local graph checked against Neptune. The live search button on 8504 and the Workbench graph are separate checks.",
            ),
            (
                "Which one is the newer experiment?",
                "Quality experiment on 8501 uses eight ways to find songs and a set of learned decision trees. That’s my challenger. Only warm-v1 has a protected test result. I compared them on two other validation samples.",
            ),
        ),
    ),
    19: Topic(
        "Data, IDs, unknown songs",
        "How did I clean the playlists?",
        5,
        (("Schema", G + "SCHEMA.md"), ("Audit", AUDIT + "#lineage-and-leakage")),
        (
            (
                "What did you start with? Was there a rating for every song?",
                "Art of the Mix gave me ordered playlists. The Million Song Dataset gave me identities and descriptions. Last.fm added tags. Putting a song in a playlist is an implicit signal. I have no play counts or star ratings.",
            ),
            (
                "What is a curator? Can you call that person the listener?",
                "A curator is the person who made the playlist. One creator can make several lists. I know what they included, but I don’t know who listened or which songs they disliked.",
            ),
            (
                "How did you know that two records describe the same music?",
                "I used song IDs and checked the recording and artist IDs across the metadata sources. Matching titles alone could mix up covers. I kept 293 ambiguous warm songs for playlist evidence and left their metadata missing.",
            ),
            (
                "Why is 99.66% coverage compatible with losing half the data?",
                "The denominator changes. Only 622,152 of 1,393,651 training positions had a song ID. Among the 85,051 distinct songs I could identify, 84,758 had a strict metadata match.",
            ),
            (
                "What exactly did you do with a missing song?",
                "For A, unknown, C, I can say A and C share a playlist. I cannot say C followed A directly. I break the sequence there. I never create a training example across that gap.",
            ),
            (
                "What is a window? Why four songs?",
                "A window is four consecutive, different songs. I show the first and fourth and ask for the middle two in order. Removing 1,169 repeats from 81,330 training windows left 80,161 distinct examples.",
            ),
        ),
    ),
    20: Topic(
        "Leakage, dates, sampling",
        "How did I keep the test fair?",
        6,
        (("Split code", G + "data_pipeline/aotm.py#L39-L75"), ("Audit", AUDIT)),
        (
            (
                "What is leakage? Why split whole playlists by date?",
                "Leakage is learning from information that should be hidden. I kept whole playlists together. Of 101,343 dated lists, I trained on the first 70,940, compared ideas on 15,201 and reserved the last 15,202 for testing.",
            ),
            (
                "Can you prove the dates don’t overlap?",
                "On 13 December 2004, training ended at 13:51 and validation began at 14:34. On 9 August 2006, validation ended at 00:25 and test began at 01:30. The archive gives no time zone.",
            ),
            (
                "What did you fit on training data only?",
                "Song popularity, creator choices, transitions, the tag vocabulary and the compact song features all come from training rows. I checked the reconstructed counts and matrix fingerprints against the saved versions.",
            ),
            (
                "Why just 450 playlists? What does seed 42 do?",
                "I used a repeatable development sample. I drew one eligible unseen window per selected playlist, excluding earlier duplicates. Seed 42 fixes the random choices. The two hidden songs give 900 positions.",
            ),
            (
                "Could the original sample make the task look easier?",
                "Yes. Both outside songs came from the 2,500 most popular training songs. They have more history. I kept the 64 missing answers as misses. So the ceiling for this catalog is 836 out of 900, or 92.89 percent.",
            ),
            (
                "Can you promise everything was available on the original date?",
                "I can defend the order of the playlist events. Some artist details and tags were assembled later. I can’t prove they were known on the playlist date, and the same creator can appear more than once.",
            ),
        ),
    ),
    21: Topic(
        "TF-IDF, SVD, Adamic-Adar",
        "How did songs become numbers?",
        6,
        (("Tag code", G + "retrieval/modalities.py#L24-L40"), ("Features", NEURAL)),
        (
            (
                "What are collaborative and content signals?",
                "Collaborative means people put songs together. Content means they share descriptions, like piano or indie. One can help when the other has little evidence.",
            ),
            (
                "What does the playlist matrix look like?",
                "Each row is one of 68,312 training playlists with known songs. Each column is one of 85,051 songs. One means present. I store the 621,027 memberships and omit empty cells. Adding a column gives popularity.",
            ),
            (
                "How did you clean tags? What is DF3?",
                "I cleaned case and spaces, ignored empty or zero-weight tags and kept the largest duplicate weight. DF3 means a tag must occur on three training songs. I cut 221,438 labels to 65,629 and kept 67,083 of 67,606 tagged songs.",
            ),
            (
                "What does TF-IDF mean? Why use it?",
                "Term frequency measures how strongly a tag describes a song. Inverse document frequency gives rarer tags more weight. I soften big counts with a logarithm so a common label doesn’t drown out specific clues.",
            ),
            (
                "What is SVD? Why 128 dimensions?",
                "Singular value decomposition compresses a large table into a few repeating patterns. I kept 64 numbers for playlist patterns and 64 for tags. I scaled and joined them. That’s a compact design choice, with no claim that 128 is optimal.",
            ),
            (
                "What is Adamic-Adar? Why use creators as well as playlists?",
                "Two songs can share a creator even on different playlists. I give less credit to a creator who chose thousands of songs. The weight falls as the logarithm of their number of distinct songs grows.",
            ),
        ),
    ),
    22: Topic(
        "MLP, training, loss, seed",
        "How did I train the network?",
        3,
        (
            ("Network", G + "retrieval/masked_bridge.py#L20-L44"),
            ("Training", G + "experiments/masked_bridge.py#L28-L93"),
        ),
        (
            (
                "What is an MLP and what does it predict?",
                "A multilayer perceptron is a small neural network that learns how inputs work together. It sees both outside songs and produces two different search vectors, one for each gap.",
            ),
            (
                "Walk me through the layers.",
                "I transform each 128-number endpoint and join the two. Two layers of width 256, with a smooth nonlinear function called GELU between them, produce two 128-number outputs. That lets the model learn more than a straight average.",
            ),
            (
                "What is an embedding? Which one goes into OpenSearch?",
                "An embedding is a list of numbers representing an item. A separate learned layer transforms each song’s input into its search vector. I index that output. I calculate the two query vectors when the user supplies the endpoints.",
            ),
            (
                "What is your loss function in plain words?",
                "Sampled cross-entropy penalizes the network when it gives the real song too little weight among alternatives. During training I divide scores by 0.07 to sharpen differences. At search time I use the dot product directly.",
            ),
            (
                "Where did the negative examples come from?",
                "I used other middle songs in the batch plus 2,048 random alternatives. I removed duplicates and masked both endpoints and the other correct song. An unchosen alternative could still sound good.",
            ),
            (
                "What is an epoch, a batch or a seed?",
                "One epoch is a pass through the examples. I trained for ten passes, updating weights in groups of up to 512. I kept seed 86 so I could reproduce the same reference. I used Apple GPU acceleration for training and CPU for this demo.",
            ),
        ),
    ),
    23: Topic(
        "Transformer, ablation, audio",
        "Why did I keep the MLP?",
        16,
        (("EXP-53 table", NEURAL), ("Other trials", DISCOVERIES)),
        (
            (
                "What is a Transformer? Did you compare the models fairly?",
                "It uses attention to let each position weigh information from the others. I hid two positions. In EXP-53 both models had the same inputs, examples, training schedule and 100 guesses per gap. They differed in size.",
            ),
            (
                "Which actually won? Be specific.",
                "Alone, the Transformer found 116 of 900 and the MLP found 112. With shared creators and tags, the MLP found 158 and the Transformer 155. The MLP had about 164,000 parameters versus 299,000. I kept the smaller hybrid. Three hits is a narrow margin.",
            ),
            (
                "What is an ablation? Was the neural part even useful?",
                "I remove one part and check what changes. Creator overlap and tags found 139 songs. Adding the MLP brought that to 158. A simple shared-playlist method alone found 143. I had to beat strong simple ideas.",
            ),
            (
                "Does the last song really matter? How did you check?",
                "In EXP-59 I replaced the destination with one of similar popularity and tag availability. Recall fell from 17.56 to 10.56 percent. The model used the destination. That still leaves musical quality open.",
            ),
            (
                "Why leave out raw sound and lyrics?",
                "I tried tempo and loudness. They found only 2 of 900 at 100 in EXP-41 despite broad coverage. That tests simple sound features. I haven’t evaluated richer audio or cleared rights and identity matching for lyrics.",
            ),
            (
                "Why not train harder or weight recent playlists more?",
                "In EXP-65 harder alternatives lost 0.56 percentage points against the matched random control. In a separate training check, time decay scored 6.75 versus 7.05 percent. Both differences were uncertain. I kept the simpler rules.",
            ),
        ),
    ),
    24: Topic(
        "OpenSearch, BM25, index",
        "How does word search work?",
        7,
        (("Mapping", G + "deployment/day11/search.py#L26-L91"), ("EXP-77", EX77)),
        (
            (
                "What is an index? What is a mapping?",
                "An index is a searchable collection. My mapping tells OpenSearch how to read each field. Song IDs need exact matches, titles need word search, popularity is a number and the embedding holds 128 numbers.",
            ),
            (
                "What is BM25? What do k1 and b control?",
                "Best Match 25 scores matching words. Rare words help more. Repeating the same word gives smaller and smaller gains. I set k1 to 1.2 for that effect and b to 0.75 to adjust for longer fields.",
            ),
            (
                "How does a text query use both ends of the playlist?",
                "For the first gap I give twice the weight to the opening song’s words. For the second I reverse that. I exclude both outside songs. The live artist lookup is a separate first step that identifies those songs.",
            ),
            (
                "Why artist and title? Did adding fields help?",
                "At 100 guesses, artist and title found 64 of 900. Adding album found 59. Adding tags too found 62. Giving some fields extra weight found 64. I used the simple first version for the classroom comparison.",
            ),
            (
                "Why does the offline BM25 table show 65 instead of 64?",
                "My earlier code used local word counts in one text representation. OpenSearch scores separate fields, lowercases terms and folds accents. Both use BM25, but the text processing and scoring details differ.",
            ),
            (
                "Why one index? How do you know ingestion worked?",
                "One ID keeps each song’s words and vector together. I sent up to 250 at a time, checked each response and bounded retries. I verified 85,051 documents and vectors. The primary store was about 576 MB, excluding replicas and extra memory.",
            ),
        ),
    ),
    25: Topic(
        "HNSW, ANN, cosine, FAISS",
        "How does vector search work?",
        7,
        (("Vector audit", AUDIT + "#why-inner-product-is-necessary"), ("EXP-79", EX79)),
        (
            (
                "What are k-NN and ANN? Why HNSW?",
                "Nearest-neighbour search finds the k closest matches. ANN is an approximate shortcut. HNSW stands for Hierarchical Navigable Small World. It follows long jumps, then local links, to avoid checking every song.",
            ),
            (
                "What is FAISS? Is that the same graph as Neptune?",
                "FAISS is the vector search engine I used in OpenSearch 2.19.0. Its links help navigate similar vectors. Neptune’s links represent actual relationships such as one song following another.",
            ),
            (
                "What do M and ef mean in your mapping?",
                "M of 16 controls how many links the index builds around a point. I used a construction search width of 128 and a query width of 1,024. Exploring more options can improve accuracy and cost time.",
            ),
            (
                "Why inner product instead of cosine?",
                "An inner product multiplies matching entries and adds them. Cosine also divides by the lengths. My trained scorer uses the first rule. It matched all 76,545,900 checked scores exactly on the CPU.",
            ),
            (
                "Why were 260 vectors shorter than one?",
                "Those songs had no tags after filtering and tiny playlist features. A safety floor of one trillionth in the division left their lengths below one. Cosine would amplify them. It changed the order in 51 of 900 top-500 lists.",
            ),
            (
                "Does 99.90% mean the model predicted nearly every song?",
                "That’s agreement with exact vector search at 100. Both methods found just 112 of 900 historical answers, or 12.44 percent. None of the 260 short vectors was a target here, so I can’t infer quality for them.",
            ),
        ),
    ),
    26: Topic(
        "Neptune, Gremlin, parity",
        "What do the arrows prove?",
        8,
        (
            ("Graph export", G + "data_pipeline/graph_export.py#L67-L84"),
            ("EXP-78", EX78),
        ),
        (
            (
                "Why use Neptune? Could you do it locally?",
                "Yes. My local table is fast for a direct lookup. Neptune lets me follow typed relationships such as song to creator to another song and inspect that path. I still use the local version to check the answers.",
            ),
            (
                "What are vertices, edges and weights?",
                "A vertex is a point. I have 85,051 songs, 13,126 artists, 11,916 creators and 65,629 tags. An edge connects two points. On a next-song arrow the weight counts how often I saw that order in training.",
            ),
            (
                "What exactly are the five links in your schema?",
                "NEXT_TRACK means next in order. SKIP_TRACK means two positions away. It says nothing about pressing skip. PERFORMED_BY links an artist, HAS_TAG adds a description and SELECTED joins a creator to a song.",
            ),
            (
                "How do you use direction? What is Gremlin?",
                "I look forward from the opening and backward from the destination. Gremlin is the language I use to follow those links. This small picture requests up to three next songs, one artist and three tags.",
            ),
            (
                "How did you load it safely? What is S3?",
                "S3 is file storage. I staged nine checked files under the assigned prefix. Every point, arrow and endpoint used that scope. The loader ran inside the private network. I verified 175,722 points and 2,868,316 arrows.",
            ),
            (
                "What does parity mean? Did you query Neptune for every live click?",
                "Parity means the same answers. In EXP-78 I compared all 900 ordered neighbour lists and their weights. They matched. The saved classroom comparison used local copies. The Mac app doesn’t call Neptune on every click.",
            ),
        ),
    ),
    27: Topic(
        "Recall, RRF, MostPop, PPR",
        "Why did fusion lose five hits?",
        10,
        (("Stage 1", REVIEW + "Stage%201"), ("EXP-79", EX79)),
        (
            (
                "What is retrieval? Why 100, when you only show five?",
                "Retrieval builds a shortlist of possible songs for each gap. Keeping 100 leaves choices for ranking while limiting pairs to 10,000. I also checked 500 as a separate diagnostic. Five is the number of pairs shown.",
            ),
            (
                "Why start with MostPop?",
                "It always picks the most frequent eligible songs. It sets a simple bar. At 100, popularity found 63 of 900, word search 64, tag similarity 102, vector search 112 and direct links 41. Direct links left 723 lists short.",
            ),
            (
                "Explain reciprocal rank fusion with one example.",
                "I use list positions because a text score and a count have different units. A song ranked first on one list and tenth on another gets 1/61 plus 1/70. Adding 60 softens the advantage of first place.",
            ),
            (
                "Did the three sources complement each other?",
                "I took up to 1,000 results per source, then kept 100 per gap. I gained 33 answers and lost 38 relative to vectors. All 38 were supported by vectors alone. Fusion favored agreement and ended at 107 of 900.",
            ),
            (
                "Are 107 hits the same as 107 complete bridges?",
                "No. That’s 11.89 percent of individual positions. Only 24 of 450 playlists had both answers in the correct lists. The frozen local hybrid found 158 positions and kept both for 34 playlists.",
            ),
            (
                "Why not walk farther in the graph with Personalized PageRank?",
                "That method explores links and keeps returning to the starting points. With tags at 500, it kept both songs in 56 cases versus 51 for direct links and tags. Local P95 rose from 28 to 107 milliseconds. The gain was uncertain.",
            ),
        ),
    ),
    28: Topic(
        "Cornac, BPR, blend, switch",
        "Why these five ranking clues?",
        11,
        (("Weights", G + "reranking/sprint.py#L75-L104"), ("Logistic  /  36", 36)),
        (
            (
                "What makes Stage 2 heavy? How was the comparison fair?",
                "I spend more time per song once the list is small. I saved 100 candidates for each of 900 gaps. Every ranker started with the same 90,000 entries in the same order. A missing song could never be added.",
            ),
            (
                "What are the actual weights? Who chose them?",
                "I fixed 35 percent neural, 30 shared creators, 15 tags, 10 Cornac and 10 original rank. It gives the strongest say to learned fit and creator overlap while keeping other clues. These are transparent design choices. I haven’t proved they’re optimal.",
            ),
            (
                "Why normalize? What if a feature is missing?",
                "I map each clue’s lowest and highest available scores to zero and one within a gap. Constant scores add no distinction. For a missing clue, I share its weight across the remaining clues. The score helps sort this list.",
            ),
            (
                "What are Cornac and BPR?",
                "Cornac is a recommendation library. Bayesian Personalized Ranking learns to put a selected song above an unobserved alternative. I used creators’ selections, 32 learned factors and 25 passes. This is indirect evidence of fit.",
            ),
            (
                "Did a learned ranker beat your fixed choices?",
                "At ten, Cornac alone got 13 hits, neural alone 27, a transferred tree 20, logistic regression 40 and the fixed blend 41. A one-hit difference is weak evidence. I can explain exactly how the blend produced a score.",
            ),
            (
                "What is a switching hybrid? Did it ever switch?",
                "For weak history I tried 70 percent tags and 30 percent rank. It switches below ten training playlists for an endpoint or without usable collaborative scores. No popular-endpoint case triggered it. All 50 low-support checks did.",
            ),
        ),
    ),
    29: Topic(
        "P@10, NDCG, MRR, interval",
        "How do I read these scores?",
        11,
        (("Stage 2", RANK), ("Intervals", EX81)),
        (
            (
                "Explain precision and recall without a formula.",
                "Recall asks how many real answers I found. Precision asks how many guesses were right. At ten, 41 of 900 gaps had a match, or 4.56 percent. Only 41 of 9,000 guesses matched, so precision is 0.00456.",
            ),
            (
                "Why is precision so tiny even for a good list?",
                "There is one recorded answer per gap. Even a perfect list gets one hit in ten guesses, so the maximum is 0.10. My result is still low. An unrecorded suggestion might be good, but I have no rating for it.",
            ),
            (
                "What is NDCG? Say the letters, then give me an example.",
                "Normalized discounted cumulative gain rewards an early hit. With one answer, first earns 1, third earns 0.5 and outside ten earns zero. I average over all gaps. Mean reciprocal rank, or MRR, averages one divided by the hit’s rank, with zero for misses.",
            ),
            (
                "Why does one row say 31 and another 29?",
                "Raw fusion got 31 top-ten hits. Combining songs into valid pairs and reading distinct songs back from those pairs left 29. I kept the raw 31 as the reference for the blend’s 41. These are different steps.",
            ),
            (
                "Is the ranking improvement statistically convincing?",
                "NDCG rose from 0.0209 to 0.0246. The change was 0.00373. Its 95 percent interval ran from -0.00227 to +0.00994. It includes zero. Precision rose by 0.00111 with a lower bound of zero. I call that tentative.",
            ),
            (
                "What is a paired bootstrap? Why use it?",
                "I draw 450 playlists with replacement, keep both gaps together and compare both methods on those same draws. I repeat 2,000 times to see how much the difference moves. This doesn’t remove bias from trying many ideas.",
            ),
        ),
    ),
    30: Topic(
        "Pairs, MMR, ILD, Gini",
        "How do I pick the final five?",
        12,
        (("MMR code", G + "retrieval/release_policy.py#L45-L65"), ("EXP-82", EX81)),
        (
            (
                "How do you combine two separate lists into pairs?",
                "I try up to 100 times 100 ordered combinations. I reject a repeated middle song. I multiply the two ranks and prefer smaller products. For example, ranks two and three beat ranks one and eight because six is less than eight.",
            ),
            (
                "What is MMR? Why 0.25?",
                "Maximal marginal relevance rewards a good pair and penalizes repeating artists I already showed. From the best 100 pairs I pick five, one at a time. I subtract up to 0.25 from a zero-to-one relevance score for artist overlap.",
            ),
            (
                "How did you measure diversity? What is Jaccard distance?",
                "Intra-list diversity, or ILD, averages the differences between pairs of suggestions. If two pairs have one artist in common out of three unique artists, their overlap is one third and their distance is two thirds.",
            ),
            (
                "Did the diversity rule help or hurt?",
                "In the classroom comparison artist diversity rose from 0.464 to 0.640. NDCG slipped from 0.02465 to 0.02429. That’s why I can defend a modest penalty for variety. I still need listeners to judge the trade-off.",
            ),
            (
                "What is Gini? Does more variety prove fairness?",
                "Gini measures how concentrated exposure is. Zero means equal shares. Values near one mean a few artists dominate. Artist Gini across the top-ten positions stayed at 0.9872. One screen can look varied while the same artists keep returning.",
            ),
            (
                "What about popularity bias, the long tail and artist caps?",
                "I call songs below the first 10,000 by popularity the long tail. A penalty raised their top-ten share from 2.82 to 3.19 percent but hurt NDCG. A strict artist cap needed 900 exceptions in 2,250 places. I kept both as experiments.",
            ),
        ),
    ),
    31: Topic(
        "Low scores, pair losses",
        "Where did the answers go?",
        15,
        (("Classroom", RANK), ("Challenger", NEW)),
        (
            (
                "Why are the scores so low? Start with the 450 classroom cases.",
                "I am trying to recover two specific songs in order. Of 450 playlists, 390 had both songs in the catalog. The combined search lists contained both for just 83. Only 24 kept both after the cut to 100 per gap.",
            ),
            (
                "Could perfect ranking fix that? Give me a ceiling.",
                "With those fixed lists, even perfect pair scoring could solve at most 24 of 450. After ranking, only five true pairs were in the 100-pair shortlist. So changing the display alone could solve at most five. We displayed zero.",
            ),
            (
                "What actually improved on the screen?",
                "In EXP-111, 17 of 450 playlists showed at least one correct position before the heavier ranking and variety rules. Afterward it was 18. Ten gained a match and nine lost one. That’s a very small net change.",
            ),
            (
                "Why not demand three observed transitions?",
                "In EXP-43, a three-step path existed for 447 of 450 endpoints. Only one case had the actual answer on such a path. Many songs have never been seen together. Requiring all three edges would exclude good possibilities.",
            ),
            (
                "Did you try learning whether the two middle songs fit together?",
                "Yes. On 1,322 internal training checks, EXP-89 used evidence from the other gap. Three pairs entered and three left. In EXP-98 a learned compatibility score kept 15 true pairs on the shortlist versus 16 before. Exact hits stayed at three.",
            ),
            (
                "Why keep a simple rank product if the songs depend on each other?",
                "It’s a baseline I can reproduce. In EXP-66 the learned pair tree lost about 0.00956 NDCG on average across three seeds. I’d work on finding both songs first, then test compatibility with enough genuine examples.",
            ),
        ),
    ),
    32: Topic(
        "Boosting, 15.85%, artists",
        "Did my challenger improve?",
        14,
        (("New experiments", NEW), ("Original app", DEMO)),
        (
            (
                "What changed? Is this a fair Day 13 comparison?",
                "This is a separate retrieval experiment. I take up to 200 from each source. I use the network, creators, tags, shared playlists, artists, next songs, two-step links and popularity. I rank the combined choices before keeping 100.",
            ),
            (
                "What are boosted trees? Did you train on the answers?",
                "Each new tree tries to correct earlier errors. I built 46 clues using an early training snapshot, then learned from 5,285 later training playlists. I only learned from candidates the search actually found. Validation stayed outside training.",
            ),
            (
                "Was it just the wider search? What did EXP-84 find?",
                "On the first 1,000 playlists the reference got 220 of 2,000 positions. Combining eight lists by rank got 240. Trees on the same choices got 317, or 15.85 percent. Both songs survived for 72 playlists. Just 13 pairs reached the shortlist and two reached the top five.",
            ),
            (
                "Did it happen again? Why do I also see 15.95 percent?",
                "On another 1,000 playlists I found 321 instead of 252. Across both samples recall rose from 11.80 to 15.95 percent. Grouping by creator gave a 95 percent interval of +3.17 to +5.24 percentage points for the gain.",
            ),
            (
                "Did the early ranks and the actual pairs improve?",
                "Across both samples, precision at ten rose by 0.00230 and NDCG by 0.01032. Both songs survived in 141 of 2,000 playlists. Just four complete pairs reached the first five, or 0.20 percent. More hits did not make pair recovery reliable.",
            ),
            (
                "How well did you do across different artists?",
                "In 1,171 playlists both hidden artists differed from the outside artists. Recall rose from 9.78 to 13.62 percent. Neither model showed the exact pair once. I’d test wider artist discovery before adding more rules to the last five.",
            ),
        ),
    ),
    33: Topic(
        "API, P95, cache, failure",
        "What really ran in 61 ms?",
        13,
        (("API shape", LOCAL + "8515/v1/schema"), ("EXP-83", EX83)),
        (
            (
                "What is an API? What gets cached?",
                "The API is the agreed way the screen asks the server for suggestions. Streamlit sends my two inputs. The CPU server loads the model once and reuses it. The client keeps its connection. I calculated fresh suggestions on each timed click.",
            ),
            (
                "What does P95 mean? Was 61 ms the first click?",
                "I measured from the click until results appeared. For the known example the first took 79.6 milliseconds. I sorted the next 30 times. The 29th was 61.3. That’s the 95th percentile. The new-listener P95 was 48.8.",
            ),
            (
                "What passed and what missed the target?",
                "Both local presets cleared the Day 14 browser target of 300 milliseconds. In EXP-77 the short AWS word and vector calls missed 20 milliseconds on the client. In EXP-83 the remote app route missed my 150 millisecond goal.",
            ),
            (
                "Where did the 531 milliseconds go?",
                "OpenSearch with a local graph took 531.06 milliseconds at P95 over 200 follow-ups. Retrieval alone was 506.47. That includes remote work and transport. I can’t subtract two percentiles and call the rest network time.",
            ),
            (
                "What would you optimize? What did you actually measure?",
                "I tried combining only returned IDs. Local fusion P95 fell from about 1 millisecond to 0.18 per gap with all 90,000 places unchanged. That saves little against remote search. Next I’d measure both services together inside the private network.",
            ),
            (
                "What if the demo breaks?",
                "A busy worker or a 250 millisecond wait triggers a labeled list of popular songs. An ambiguous title returns no match. A service error clears old results. If AWS access expires, I show the dated saved checks and identify them as saved.",
            ),
        ),
    ),
    34: Topic(
        "Protected test, evidence",
        "Which results can I defend?",
        15,
        (("Model card", MODEL), ("Locked policy", G + "configs/release_v1.json")),
        (
            (
                "What does frozen mean? What prevents a quiet change?",
                "I fixed the model, input preparation, ranking settings and evaluation cases before the later test. File fingerprints let me detect changes. All later research is separate. I haven’t used the protected outcomes to retune the model.",
            ),
            (
                "What is your actual test score?",
                "On 1,000 later playlists warm-v1 found 199 of 2,000 positions at 100, or 9.95 percent. Both songs survived for 33 playlists. Zero exact pairs made the first five. NDCG at ten was 0.01318.",
            ),
            (
                "Why is that below the 17.56 percent in the walkthrough?",
                "The 17.56 percent came from the earlier popular-endpoint validation sample. On the later test only 17 of 1,000 cases had two equally popular endpoints by that rule. There were 513 unavailable answers. Recall on known songs alone was 13.38 percent.",
            ),
            (
                "Did you beat a meaningful baseline on the later test?",
                "At 100, opening-song evidence found 3.05 percent and creator overlap with tags found 9.10 percent. The frozen hybrid reached 9.95. Its gain over creators and tags was 0.85 percentage points, with an interval of 0.15 to 1.60.",
            ),
            (
                "Did you pass all the goals you set?",
                "I met four of six measured relative targets. The gain in NDCG over the opening baseline was 0.00788, below my 0.01 target. Exposure concentration didn’t improve. I’m still missing a joint deployment measurement.",
            ),
            (
                "Why not replace the reference with the challenger?",
                "The challenger improved on same-period validation. That’s useful evidence, but repeated development and shared creators limit what I can claim. I’d lock a new protocol and use a fresh independent sample before promoting it.",
            ),
        ),
    ),
    35: Topic(
        "Cold start, users, novelty",
        "Would people like the songs?",
        4,
        (("Cold trials", DISCOVERIES), ("New results", NEW)),
        (
            (
                "What is cold start? Is a new listener the same as a new song?",
                "A new listener has no history. A cold song has no training appearances. Here I match the listener’s tags to warm songs, give the nearer end twice the weight and fill gaps with popular music.",
            ),
            (
                "Why do some counts say unknown and others say zero?",
                "With only tags, there is no opening or closing song to look up. Those links are unknown. I know the two middle songs, so I can count their link. Zero means I checked and never saw that order in training.",
            ),
            (
                "Why not put all 998,453 songs in the live system?",
                "Only 85,051 had training history. The other 913,402 had descriptions. At 500, reserving five percent for cold songs found one of 64 missing answers. Total hits fell from 276 to 274.",
            ),
            (
                "Does discovery mean you found the original song?",
                "In EXP-85 I gave a less popular song a chance in fifth place. Lists showing a long-tail song rose from 225 to 621 per 1,000. Artist variety fell slightly. I still need feedback on whether people liked the change.",
            ),
            (
                "Have people actually listened? How would you test that?",
                "I have zero participant responses. I prepared a blinded, randomized comparison for 20 people with ten judgments each. It compares the challenger with the reference, the opening-only rule or the original pair. I need consent and permitted audio.",
            ),
            (
                "What is the practical value? What would count as success?",
                "I give a playlist maker five options. A different pair could still be useful. I’d ask people to choose a version and rate coherence, smoothness, novelty, discovery and willingness to save.",
            ),
        ),
    ),
    36: Topic(
        "Logistic, calibration, reasons",
        "Can I trust the ranking score?",
        11,
        (("Fit code", G + "models/sprint_calibration.py#L26-L84"), ("EXP-81", EX81)),
        (
            (
                "What is the logistic stack on the Stage 2 screen?",
                "It’s a second model that learns how to combine earlier scores. Logistic regression weights 13 clues, like tag similarity, the earlier rank and the number of transitions, then maps the result between zero and one.",
            ),
            (
                "How is that different from your five fixed weights?",
                "I chose the five weights myself. The logistic model learned its weights from 1,500 later training cases. I built its inputs from earlier training playlists, so it couldn’t use a case to create its own history.",
            ),
            (
                "What does calibration mean? Is the app score a probability?",
                "Calibration asks whether events predicted at ten percent actually happen about ten times in a hundred. The app’s blend is just a relative score. The logistic experiment estimates historical matches among retrieved candidates.",
            ),
            (
                "How did you check that estimate?",
                "I used the Brier score, the average squared gap between the probability and the outcome. Lower is better. I got 0.001179 versus 0.001188 for a constant estimate. Only 400 of 300,000 training entries were positive, so the small numbers need context.",
            ),
            (
                "Did the logistic improvement clear zero?",
                "Compared with raw fusion, precision improved by 0.001. The 95 percent interval ran from 0.00011 to 0.002. The NDCG interval included zero. I tried several methods on this sample, so I treat that precision result as exploratory.",
            ),
            (
                "How do you know the song explanation is true?",
                "I check which search found the song. I calculate each clue’s weighted share and verify the shares add up to the score. I show the largest contribution and actual transition counts. That explains my algorithm’s decision. It can’t tell me someone’s taste.",
            ),
        ),
    ),
}
