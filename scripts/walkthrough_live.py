"""Run with python -m scripts.walkthrough_live. Private click and speech cards."""

import json
import os
from pathlib import Path

from reportlab.lib.utils import simpleSplit

from scripts.presenter_guide import (
    BLUE,
    BOLD,
    BRICK,
    DEMO,
    EX77,
    EX78,
    EX79,
    EX81,
    EX83,
    GH,
    INK,
    LIVE,
    MINT,
    MUTED,
    NEPTUNE,
    REVIEW,
    ROOT,
    RULE,
    RUN,
    TEAL,
    VOICE,
    WIDTH,
    G,
    Guide,
    L,
    display_name,
)
from scripts.walkthrough_questions import FINDER, PROMPTS, TOPICS

OUT = ROOT / "output/pdf/Playlist-Bridge-Click-and-Say-QA.local.pdf"
APP = "http://127.0.0.1:8505/"
API = "http://127.0.0.1:8515/v1/"
GRAPH = REVIEW + "Neptune"
ONE = REVIEW + "Stage%201"
TWO = REVIEW + "Stage%202"
NEW = REVIEW + "New%20experiments"
DATA = REVIEW + "Data%20preparation"
MAP = G + "deployment/day11/search.py#L44-L75"
PREP = G + "data_pipeline/aotm.py#L93-L114"
RANK = G + "reranking/sprint.py#L80-L94"
FLOW = G + "deployment/sprint/scorecard.py#L200-L218"
CHECK = G + "deployment/day11/workbench.py#L310-L346"


class Cards(Guide):
    total = FINDER + len(TOPICS)
    footer_link = (f"QUESTION FINDER     /     {FINDER}", FINDER)

    def close(self):
        if self.i in PROMPTS:
            ref, question, answer = PROMPTS[self.i]
            assert ref in TOPICS
            lines = simpleSplit("“" + answer + "”", VOICE, 16, WIDTH - 28)
            height = 37 + len(lines) * 18
            y = max(self.y + 3, 878 - height)
            self.box(L, y, WIDTH, height, BLUE, 6)
            self.label(L + 13, y + 19, "IF ASKED", 10.5, BOLD, TEAL)
            self.label(L + 83, y + 19, question, 13, BOLD, INK, L + WIDTH - 93)
            self.label(L + WIDTH - 84, y + 19, f"MORE   /   {ref}", 11, BOLD, TEAL)
            for k, line in enumerate(lines):
                self.label(L + 13, y + 40 + 18 * k, line, 16, VOICE)
            self.target(ref, L, y, WIDTH, height)
            self.y = y + height
        super().close()

    def questions(self):
        self.page(
            "Private notes   /   choose a question",
            "What did the professor ask?",
            "CLICK ANY ROW",
        )
        assert self.i == FINDER
        self.line(
            "Give the short answer first. Click Back to demo when you’re ready to continue.",
            15,
        )
        self.table(
            ("PAGE", "IF YOU HEAR...", "WHAT YOU CAN EXPLAIN"),
            [(str(n), topic.keywords, topic.title) for n, topic in TOPICS.items()],
            [60, 218, 310],
            links=list(TOPICS),
            size=13.4,
        )
        self.links(("Start speaking", 3), ("One minute", 16), ("Closing answers", 15))
        for number, topic in TOPICS.items():
            self.page(
                "Professor questions   /   " + topic.keywords,
                topic.title,
                "PRIVATE   /   ANSWER ONLY IF ASKED",
            )
            assert self.i == number
            self.links(
                (f"Back to demo  /  {topic.back}", topic.back),
                ("Question finder", FINDER),
                *topic.proof,
            )
            for question, answer in topic.qa:
                self.box(L, self.y + 3, 4, 15, TEAL, 1)
                self.line(question, 15, BOLD, TEAL, indent=12, after=5)
                self.line("“" + answer + "”", 17.5, VOICE, after=16)

    def scene(self, part, title, clock):
        self.page(part, title, clock)
        self.box(L, self.y, WIDTH, 30, INK, 4)
        self.label(L + 11, self.y + 20, "DO THIS ON SCREEN", 11, BOLD, "#FFFFFF")
        self.label(L + 227, self.y + 20, "SAY THIS AS YOU DO IT", 11, BOLD, "#FFFFFF")
        self.y += 34

    def cue(self, action, script, target=None, quiet=False):
        self.step += 1
        action_lines = simpleSplit(action, BOLD, 13.8, 176)
        script_lines = simpleSplit(
            script if quiet else "“" + script + "”", VOICE, 17, 349
        )
        h = max(len(action_lines) * 17 + 16, len(script_lines) * 19.5 + 16)
        self.box(L, self.y, 208, h, MINT if target else "#F1F5F7", 5)
        if target:
            self.target(target, L, self.y, 208, h)
        self.label(L + 8, self.y + 23, str(self.step), 11, BOLD, MUTED)
        for k, line in enumerate(action_lines):
            self.label(
                L + 25,
                self.y + 21 + k * 17,
                line,
                13.8,
                BOLD,
                TEAL if target else INK,
                L + 205,
            )
        for k, line in enumerate(script_lines):
            self.label(
                L + 226,
                self.y + 21 + k * 19.5,
                line,
                17,
                VOICE,
                BRICK if quiet else INK,
            )
        self.box(L + 220, self.y + h, WIDTH - 220, 0.65, RULE)
        self.y += h + 4


def build():
    b = Cards()
    b.c.setTitle("Playlist Bridge | Click, say and answer | Day 14")
    p, q, links, note = b.scene, b.cue, b.links, b.note
    book = display_name("PB_DEMO_NOTEBOOK", "the assigned recommender Workbench")
    folder = display_name("PB_DEMO_FOLDER", "your assigned folder")
    labels = ROOT / "artifacts/interim-review/day14/bridge-labels.local.json"
    names = (
        json.loads(labels.read_text())
        if labels.is_file()
        else ["the first suggestion", "the second suggestion"]
    )
    first, second = [s.split(" — ")[0].strip() for s in names]
    result = json.loads(
        (ROOT / "experiments/results/day14_v1/browser.json").read_text()
    )
    warm = result["warm"]["p95"][0]
    cold = result["cold"]["p95"][0]
    b.page(
        "Start here   /   professor walkthrough",
        "Playlist Bridge  |  Click and say",
        "DAY 14     /     DEC 17, 2026",
    )
    links(
        ("Start the demo", APP),
        ("Speak from page 3", 3),
        ("Professor questions", FINDER),
        ("AWS setup", 9),
    )
    b.panel(
        "Professor, I’ve picked the first and last songs for a playlist. I want two songs in the middle. I’ll show you how my system chooses them and why it sometimes gets them wrong.",
        "YOUR FIRST SENTENCE",
    )
    b.line(
        "Share only the demo window. Read the right column. Brown notes are private. Click a blue answer for details or use Question finder on any page.",
        15,
    )
    b.table(
        ("PAGE", "WHAT TO SHOW", "WHEN TO USE IT"),
        [
            ("02", "Private setup", "Before you share"),
            (
                "03 - 04",
                "Working app, reasons and cold start",
                "Start here if you are live",
            ),
            ("05 - 06", "GitHub and preprocessing", "Show the actual code"),
            ("07", "OpenSearch and BM25", "One read-only search"),
            ("08 - 09", "Neptune graph and AWS controls", "Use the prepared Graph tab"),
            ("10", "Stage 1 and Recall@100", "How many songs did I find?"),
            ("11", "Stage 2 and NDCG@10", "Did the ranking help?"),
            ("12", "One example and Stage 3", "Why a song moved up"),
            ("13", "Timing and the API", "Day 14 evidence"),
            ("14", "Original app and challenger", "Optional deeper dive"),
            ("15", "Closing and short answers", "Finish here"),
            ("16", "Emergency one-minute version", "If you are short on time"),
            (
                "17 +",
                "Professor questions and answers",
                "Find a term or defend a choice",
            ),
        ],
        [79, 278, 231],
        links=[2, 3, 5, 7, 8, 10, 11, 12, 13, 14, 15, 16, FINDER],
        size=13.5,
    )
    b.line(
        "Fast route     3  /  4  /  5  /  6  /  7  /  8  /  10  /  11  /  13  /  15",
        15,
        BOLD,
        TEAL,
    )

    p(
        "Private setup   /   stay off screen",
        "Open these before the professor joins",
        "ALLOW 2 MINUTES",
    )
    q(
        "Open the Day 14 app in a fresh tab.",
        "Stay silent. Look for Known songs and two filled boxes. Leave this tab at the top. Do not submit feedback.",
        APP,
        True,
    )
    q(
        "Open GitHub on main.",
        "Keep the repository root ready. Command + Plus makes the text bigger.",
        GH,
        True,
    )
    q(
        "Open Saved review and Day 14 Timing.",
        "Open the review here. In a new browser tab press Command + O. Choose Playlist-Bridge-Day14-Timing.pdf in the project’s output/pdf folder.",
        DATA,
        True,
    )
    q(
        "Open live OpenSearch.",
        "Look for Run read-only search. If you see saved results or an error, use the backup on page 7. Never put passwords in the artist fields.",
        LIVE + "OpenSearch",
        True,
    )
    q(
        "Find the existing JupyterLab tab.",
        "Look for the seven-link Graph result. If signed out, use page 9 privately. Hide the sidebar and address bar.",
        9,
        True,
    )
    q(
        "Click the API health check.",
        "Look for ready set to true. Close just this check tab. Keep the app open. The local links work on the presentation Mac.",
        API + "health",
        True,
    )
    q(
        "Share the app window. Start on page 3.",
        "I’ll start with the app, then show the code, AWS and the results.",
        3,
    )
    note(
        "DON’T SHOW THE AUDIENCE",
        "Keep this private guide, login fields, terminal, instructor details and graph query text off screen. The prepared app and review run locally on this Mac.",
    )

    p(
        "01   /   Day 14 live demo",
        "Choose the first and last songs",
        "ABOUT 50 SECONDS",
    )
    q(
        "Open the app. Leave Known songs selected.",
        "I know how I want the playlist to start and end. The two songs in the middle are what my system has to find.",
        APP,
    )
    q(
        "Opening song. Keep or type Fake Plastic Trees Radiohead.",
        "I’m starting with Fake Plastic Trees by Radiohead. I enter the song title first and then the artist.",
    )
    q(
        "Destination song. Keep or type The Scientist Coldplay.",
        "I want to finish with The Scientist by Coldplay. I’m giving the model both ends of the playlist.",
    )
    q(
        "Click Build five bridges once.",
        "I use a small neural network called an MLP and a graph of what came next. I rank their suggestions and show five pairs.",
    )
    q(
        "Point to Bridge 1. Read its two titles.",
        "The first suggestion is "
        + first
        + ", followed by "
        + second
        + ". The order matters because they fill different gaps.",
    )
    q(
        "Point to the reason below the first title.",
        "Here, the strongest part of the score came from playlist creators who chose similar songs. I can show that evidence for each suggestion.",
    )
    q(
        "Point to 4 / 0 / 2 below Bridge 1.",
        "I saw these three steps four times, zero times and twice. Zero means that step never appeared in training.",
    )
    note(
        "IF THE RESULT CHANGES",
        "Read the actual names and counts. If you see a warning, say “The ranker was busy or timed out, so these are popular songs.” Skip the example counts.",
    )

    p(
        "02   /   explain the response and change the inputs",
        "Show how a new listener can start",
        "ABOUT 50 SECONDS",
    )
    q(
        "Scroll past Bridge 5. Click See the API response.",
        "The app gets the songs, scores, reasons and timing in one response. I keep the model on the server and use this screen to display what it returns.",
    )
    q(
        "Point to bridges. Expand the first entry if needed.",
        "Each song has its own reason. A score helps order suggestions for this gap. It isn’t the chance that someone will like the song.",
    )
    q(
        "Scroll up. Click Cold start.",
        "Now imagine I’m a new listener. I don’t have a listening history, so I’ll give the app a few words instead.",
    )
    q(
        "Opening tags. Keep ambient, piano.",
        "I’d like the start to feel quiet, with some piano.",
    )
    q(
        "Destination tags. Keep indie, rock.",
        "By the end, I’d like to move towards indie rock.",
    )
    q(
        "Click Build five bridges. Point to Bridge 1.",
        "This time the first song matched ambient and piano. The next one matched indie and rock. These are real tags from my catalog.",
    )
    q(
        "Point to unknown / 0 / unknown.",
        "I didn’t name the outside songs, so the app can’t count those two transitions. The zero in the middle means it did check those songs and found no past link.",
    )
    q(
        "Leave the choice switch off. Return to Known songs.",
        "I can collect a choice with permission. Today I’m just showing how it works. I haven’t collected listener ratings.",
    )

    p(
        "03   /   published GitHub repository",
        "Walk through the project folders",
        "ABOUT 45 SECONDS",
    )
    q(
        "Open GitHub. Point to the project name.",
        "I built Playlist Bridge as a solo capstone. I’ll follow the steps from the original playlist to the recommendations you just saw.",
        GH,
    )
    q(
        "Point to data_pipeline.",
        "This is where I clean the playlists, match song IDs and keep track of the order.",
        GH + "/tree/main/data_pipeline",
    )
    q(
        "Point to retrieval and models.",
        "Retrieval finds possible songs. The models learn from earlier playlists and the tags attached to songs.",
        GH + "/tree/main/retrieval",
    )
    q(
        "Point to deployment.",
        "Here’s the code that connects the project to Amazon OpenSearch and the Neptune graph.",
        GH + "/tree/main/deployment",
    )
    q(
        "Point to reranking.",
        "This part decides which songs go first and how to avoid showing the same artists too often.",
        GH + "/tree/main/reranking",
    )
    q(
        "Point to experiments and tests.",
        "I kept the results for each approach, even the ones that made things worse. The tests check whether the system is following the rules.",
        G + "experiments/registry.csv",
    )
    q(
        "Open SCHEMA.md. Show Playlist and Position.",
        "This file explains what each row means. A song keeps its original position, even when I can’t identify it.",
        G + "SCHEMA.md",
    )
    note(
        "WHICH VERSION IS PUBLIC?",
        "The earlier classroom code and results are on GitHub. The new Day 14 API, presenter notes and recent research are local. Use the Back button after a folder, or point at its name on the root page.",
    )

    p(
        "04   /   preprocessing and leakage",
        "Show how the data was prepared",
        "ABOUT 1 MINUTE",
    )
    q(
        "Open aotm.py. Point to lines 93 to 98.",
        "I sorted whole playlists by date. If I mixed the dates, future music choices could help me guess the past. That’s called leakage.",
        PREP,
    )
    q(
        "Point to lines 112 to 114.",
        "If I see A, an unknown song, then C, I keep the gap. Joining A directly to C would teach a false transition.",
    )
    q(
        "Open Data preparation. Point to the three rows.",
        "I had 101,343 dated playlists. I used 70,940 for training, 15,201 to compare ideas and 15,202 for the later test period.",
        DATA,
    )
    q(
        "Show the last training time and first validation time.",
        "Training ends at 1:51 PM. Validation starts at 2:34 PM on the same day. The next split also has a clean break. No playlist crosses the boundary.",
    )
    q(
        "Point below the table to 622,152.",
        "I could identify fewer than half the training positions. I kept 80,161 unique runs of four different songs and hid the middle two for training.",
    )
    q(
        "Show the 85,051 warm songs.",
        "I matched the playlist data to Million Song Dataset details and Last.fm tags. Around 913,000 additional songs had details but no training history. I kept those separate.",
    )
    q(
        "If asked, open the data audit.",
        "I counted each song once per training playlist for popularity. Repeating a song on a single playlist shouldn’t inflate that count.",
        G + "docs/day11_data_report.md#lineage-and-leakage",
    )
    links(
        ("Data contract", G + "SCHEMA.md"),
        ("Preprocessing", PREP),
        ("Next / OpenSearch", 7),
    )

    p("05   /   live Amazon OpenSearch", "Run the two searches", "ABOUT 1 MINUTE")
    q(
        "Open search.py. Point to pb_bm25 at line 48.",
        "BM25 is a word search. It rewards matching a distinctive word more than matching a word that appears in many titles.",
        MAP,
    )
    q(
        "Point to knn_vector and hnsw at lines 57 to 64.",
        "I also describe each song with 128 learned numbers. H-N-S-W follows links between similar vectors to find likely matches.",
    )
    q(
        "Click Live search. Keep Radiohead and Coldplay in the two boxes.",
        "This searches our classroom index. I’m using artists here, so the first songs may differ from my earlier choices.",
        LIVE + "OpenSearch",
    )
    q(
        "Click Run read-only search once. Wait for Verified at.",
        "This checks the actual mapping and the count. We indexed 85,051 songs, each with a vector.",
    )
    q(
        "Expand Actual index settings and mapping.",
        "Under embedding you can see 128 dimensions, FAISS and inner product. Inner product matches my neural model’s scoring rule.",
    )
    q(
        "Scroll to BM25 matches for the opening.",
        "These are the word matches. The first match for each artist gives the model its start and finish.",
    )
    q(
        "Point to HNSW suggestions for the first gap.",
        "These suggestions use both ends. They don’t need to share any words with the original song titles.",
    )
    note(
        "IF THERE IS NO TIMESTAMP OR A WARNING",
        "Open Saved settings. Say “This is the saved result from my earlier AWS check.”",
    )
    links(
        ("Saved settings", REVIEW + "OpenSearch"),
        ("Index proof", EX77),
        ("Bulk code", G + "deployment/day11/search.py#L463-L481"),
    )

    p(
        "06   /   directed graph   /   use the prepared tab",
        "Show the real Neptune graph",
        "ABOUT 1 MINUTE",
    )
    q(
        "Open graph_export.py. Show lines 67 to 74.",
        "I created four kinds of points in the graph. They represent songs, playlist creators, artists and descriptive tags.",
        G + "data_pipeline/graph_export.py#L67-L84",
    )
    q(
        "Point at NEXT_TRACK on line 76.",
        "An arrow from one song to another tells me which song came next in a playlist. I can look forward from the start and backward from the destination.",
    )
    q(
        "Switch to the ready JupyterLab tab. Find the last Graph result.",
        "Here is the actual graph in Amazon Neptune. I’ve picked a small example so we can see the relationships clearly.",
    )
    q(
        "Point to the centre song and its three NEXT_TRACK links.",
        "These three songs followed the starting song in past playlists. The arrows tell us the direction, which matters when choosing what comes next.",
    )
    q(
        "Point to PERFORMED_BY and HAS_TAG.",
        "One link takes us to the artist. Three more take us to descriptive tags. That’s why you see seven connections here.",
    )
    q(
        "Open the saved Neptune counts and label tables.",
        "These saved totals came from my AWS check. I counted 175,722 points and 2,868,316 links in our part of the graph.",
        GRAPH,
    )
    q(
        "Open EXP-78. Point to LOAD_COMPLETED.",
        "I loaded nine files. In a separate test I checked 900 lists of neighbouring songs against my local graph. All 900 matched in order and weight.",
        EX78,
    )
    links(
        ("Reopen graph privately", 9),
        ("Graph checks", CHECK),
        ("Continue to Stage 1", 10),
    )

    p(
        "Private recovery   /   skip if Graph is already open",
        "Reopen the seven-link graph",
        "PAUSE SHARING FIRST",
    )
    q(
        "Pause screen sharing before changing AWS tabs.",
        "I’ll pause while I open our classroom graph.",
    )
    q(
        "Open Mumbai Notebooks. Check the region.",
        "Silent. Use IAM user, class account ID, console username and password. Sign in. Choose Mumbai, Amazon Neptune, then Notebooks.",
        NEPTUNE,
        True,
    )
    q(
        "Select the circle beside the class Workbench.",
        f"Silent. Choose {book}. Check for Ready. Click Actions, then Open JupyterLab. A bookmarked link can expire.",
        None,
        True,
    )
    q(
        "Go straight to " + folder + ".",
        "Silent. If Graph is open, go to step 7. Otherwise click + for Launcher. Under Console choose Python 3.",
        None,
        True,
    )
    q(
        "Finder. Command + Shift + G. Paste the folder below.",
        "Silent. Open Graph-Three-Links.txt. Press Command + A, then Command + C. Include the first line, %%gremlin. Do not upload the file.",
        None,
        True,
    )
    b.line(
        "~/playlist-bridge/artifacts/interim-review", 15, "Courier-Bold", TEAL, 10, 9
    )
    q(
        "Click the empty console prompt. Paste. Shift + Enter once.",
        "Silent. Click Graph in the output. Hide the sidebar and scroll to show just the diagram. Never clear the workspace.",
        None,
        True,
    )
    q(
        "Resume sharing. Go back to page 8.",
        "This is one song with three links to other songs, one to its artist and three to tags.",
        8,
    )
    note(
        "IF ACCESS FAILS",
        "Open Neptune on page 8. Say “This is the saved structure from our AWS run.” Avoid Run All, Start, Stop and loader controls.",
    )

    p(
        "07   /   Stage 1   /   Day 12",
        "How many songs did retrieval find?",
        "ABOUT 1 MINUTE",
    )
    q(
        "Open Stage 1. Point to 450 playlists and 900 positions.",
        "In the saved classroom experiment, I hid two songs in each of 450 validation playlists. That gave me 900 gaps.",
        ONE,
    )
    q(
        "Point to Recall@100.",
        "Recall at one hundred asks how often I found the missing song in the first 100 guesses for its gap.",
    )
    q(
        "Show MostPop, then BM25 artist and title.",
        "The simplest method just recommends popular songs. It found 63 answers. Searching artist and title found 64.",
    )
    q(
        "Point to HNSW and Directed graph.",
        "Vector search found 112 answers. The graph alone found 41. For many songs there weren’t enough direct connections to fill the list.",
    )
    q(
        "Point at Three-way RRF. Highlight 107 and 11.89%.",
        "Reciprocal rank fusion gives more points for higher places on each list. It found 107 of 900, or 11.89 percent.",
    )
    q(
        "Compare 112 with 107.",
        "The other searches brought in 33 correct songs but pushed out 38. So I lost five overall.",
    )
    q(
        "Show Warm-v1 and 17.56%.",
        "My local reference did better. It found 158 using a neural network, playlist creators’ choices and tags.",
    )
    links(
        ("Public results", EX79),
        ("Source table", RUN + "retrieval.csv"),
        ("Stage 2", 11),
    )
    b.line(
        "I counted all 64 unavailable answers as misses. Even perfect warm retrieval could only find 836 of 900.",
        14,
        BOLD,
        TEAL,
    )

    p(
        "08   /   Stage 2   /   Day 13",
        "Can we put the right song higher?",
        "ABOUT 1 MINUTE",
    )
    q(
        "Open scorecard.py. Show lines 200 to 217.",
        "I saved 100 candidates for each of the 900 gaps. Every ranking method worked on the same 90,000 entries. That makes the comparison fair.",
        FLOW,
    )
    q(
        "Open sprint.py. Point to blend on lines 92 and 93.",
        "I combine five clues. They come from the neural model, playlist creators, tags, Cornac and the song’s original rank.",
        RANK,
    )
    q(
        "Open Stage 2. Point at Raw fusion, then Normalized blend.",
        "The original order put 31 correct songs in the first ten. After ranking, that went up to 41. The ranker can only move up songs already on the list.",
        TWO,
    )
    q(
        "Point to P@10. Read the two numbers.",
        "Precision at ten went from 0.00344 to 0.00456. We make ten guesses for each gap. That means 41 correct guesses out of 9,000 places.",
    )
    q(
        "Point to NDCG@10. Say each letter.",
        "N-D-C-G gives more credit when the right song is nearer the top. It rose from 0.0209 to 0.0246. The change is small, and it could be due to chance.",
    )
    q(
        "Show Cornac BPR and Logistic stack.",
        "Cornac alone found 13. The learned logistic model found 40. The blend found 41. One extra answer is too little to claim a clear winner.",
    )
    q(
        "If asked, show the confidence intervals on GitHub.",
        "I resampled whole playlists 2,000 times. The range for the NDCG change includes zero, so I’m cautious about that improvement.",
        EX81,
    )
    b.line(
        "On GitHub the 31 is in the paragraph above the table. The stage1 row shows 29 after forming distinct pairs. Use Raw fusion in the app for the comparison.",
        14,
        BOLD,
        TEAL,
    )

    p(
        "09   /   Stage 3   /   one saved example",
        "Follow a single song through ranking",
        "ABOUT 1 MINUTE",
    )
    q(
        "Stay on Stage 2. Scroll below the table.",
        "The table scores ten songs per gap. The app shows five pairs. I also checked what reached the screen.",
        TWO,
    )
    q(
        "Expand Trace one example from retrieval to display.",
        "This is one saved example from the classroom test. I’ve replaced song names with short labels. A and D stay fixed.",
    )
    q(
        "Point to S1 under First alternative.",
        "Song S1 was 14th in vector search and second in the graph. Combining the lists put it second. My ranker moved it to first for this gap.",
    )
    q(
        "Point to S2. Read 88, 16, 6 and 1.",
        "S2 was 88th in word search and 16th in vector search. Fusion put it sixth. Ranking moved it to first in gap two.",
    )
    q(
        "Point at the second row. Show original pair rank 7.",
        "This pair was seventh. I moved it higher to show a different mix of artists. The method is called M-M-R. It balances relevance with variety.",
    )
    q(
        "Scroll up to the diversity sentence.",
        "Artist variety rose from 0.464 to 0.640. The overall exposure was still concentrated on a small group of artists.",
    )
    q(
        "Show 17 and 18 out of 450.",
        "Ten playlists gained a match and nine lost one. That’s a net gain of just one. None of the five suggestions recovered the complete original pair on this sample.",
    )
    links(
        ("MMR implementation", G + "retrieval/release_policy.py#L51-L65"),
        ("Ranking CSV", RUN + "ranking.csv"),
        ("Timing", 13),
    )

    p(
        "10   /   Day 14   /   response time",
        "Show the latency evidence",
        "ABOUT 45 SECONDS",
    )
    q(
        "Open the Day 14 app. Choose Known songs and Build five bridges.",
        "I load the model once when the server starts. The app sends a short request. It doesn’t train the model when I click.",
        APP,
    )
    q(
        "Point at API round trip, then open How fast was it?",
        "That’s one request. Here’s how long it took to find, rank and explain these songs.",
    )
    q(
        "Switch to the Day 14 Timing PDF. Show browser P95.",
        "I timed each click until the results appeared. P95 is the time that about 95 percent of requests stay within.",
    )
    b.table(
        ("LOCAL BROWSER", "FIRST CLICK", "P95 OF NEXT 30", "DAY 14 TARGET"),
        [
            (
                "Known songs",
                f"{result['warm']['first'][0]} ms",
                f"{warm} ms",
                "Under 300 ms",
            ),
            (
                "Cold start",
                f"{result['cold']['first'][0]} ms",
                f"{cold} ms",
                "Under 300 ms",
            ),
        ],
        [166, 122, 157, 143],
        highlight=(1,),
        size=14,
    )
    q(
        "Keep the measured rows visible.",
        f"On this Mac I measured {warm} milliseconds for known songs and {cold} for a new listener. Both passed the Day 14 target on these two repeated examples.",
    )
    q(
        "Open EXP-83 on GitHub. Point to 531.06 ms.",
        "Live search with a local graph took over half a second. It missed my goal. I haven’t timed both services together in AWS.",
        EX83,
    )
    q(
        "If asked, show page 2 of Timing, then the API schema.",
        "Here’s the code. The API checks inputs and returns ranked songs, reasons and timing together.",
        API + "schema",
    )
    b.line(
        "One laptop. One user. Repeated inputs. The server was already loaded. Keep these private notes off the projector.",
        14,
        BOLD,
        TEAL,
    )

    p(
        "Optional   /   keep the samples separate",
        "Compare the reference and challenger",
        "ALLOW 1 MINUTE",
    )
    q(
        "Open the original app. Demo mode = Reference.",
        "I keep this reference unchanged for fair comparisons.",
        DEMO,
    )
    q(
        "Choose Neural + collaborative + semantic. Set 100 and 0.25.",
        "I keep 100 per gap and apply a small penalty for repeating artists.",
    )
    q(
        "Tick Compare with opening-track baseline.",
        "I’ll compare using both ends with a simpler rule that looks only at the opening song.",
    )
    q(
        "Type Radiohead and Coldplay. Choose Fake Plastic Trees and The Scientist.",
        "I’m keeping the same start and end in both methods. The choices in the middle can change.",
    )
    q(
        "Click Generate bridges. Open Why these candidates? under Bridge 1.",
        "This shows which search method found each song and where it ranked. Scroll down and you can also see the opening-only comparison.",
    )
    q(
        "Open New experiments. Show the two samples.",
        "Compare the rows within each new group of 1,000. The earlier 17.56 percent used only popular endpoints.",
        NEW,
    )
    q(
        "Point to the two Challenger rows.",
        "Across 2,000 playlists recall rose from 11.80 to 15.95 percent. I got the full pair in order just four times.",
    )
    note(
        "IF ASKED TO RUN THE NEW MODEL",
        "Select Quality experiment in the original app. Keep the same songs, leave the discovery switch off, click Find bridges and expand Evidence for bridge 1. Say “This version starts with a wider list of songs.”",
    )

    p(
        "Finish   /   prepare for questions",
        "Close the demo and ask for feedback",
        "READ THE FIRST TWO ROWS",
    )
    q(
        "Return to Bridge 1 in the Day 14 tab.",
        "I can explain why each song was chosen. Getting both in the right order is still hard. Other choices might sound good too.",
    )
    q(
        "Pause. Look at your professor.",
        "For my defense, should I spend more time on missed pairs or on the live AWS system?",
    )
    q(
        "If asked which model the app uses.",
        "For known songs I use an MLP and local playlist links. I blend five scores, then vary the artists. Warm-v1 is my frozen reference.",
    )
    q(
        "If asked why the scores are low.",
        "Of 450 playlists, 390 had both songs available, 83 had both retrieved and 24 kept both at 100. Five pairs made the shortlist. None reached the screen.",
    )
    q(
        "If asked about 99.90% agreement.",
        "Fast and exact vector search agreed on nearly all their choices. Both can still miss the original song.",
    )
    q(
        "If asked about the protected test, open the model card.",
        "My frozen model got 9.95 percent recall at 100 on 1,000 later cases. I left that test sealed.",
        G + "docs/model_card_warm_v1.md",
    )
    q(
        "If asked about listening tests.",
        "I prepared a blind comparison. I haven’t collected any listener ratings yet.",
    )
    note(
        "AFTER THE WALKTHROUGH",
        "Stop sharing. Sign out of AWS privately. Leave all shared resources in place.",
    )

    p(
        "Emergency version   /   one minute",
        "Only have a minute? Read this page.",
        "SEVEN QUICK STOPS",
    )
    q(
        "Open the app. Keep both examples. Click Build five bridges.",
        "I choose two songs and my app fills the gap with two more. It gives five possible bridges and explains each choice.",
        APP,
    )
    q(
        "Click Cold start, then Build five bridges.",
        "If there is no history, I use the words the listener gives me. Here the first song matches ambient and piano.",
    )
    q(
        "Open Data preparation.",
        "I split 101,343 playlists by date and learned from the earliest 70,940. Missing songs break the sequence.",
        DATA,
    )
    q(
        "Open the saved mapping, then the graph tab.",
        "OpenSearch finds songs by words and learned patterns. Neptune stores the connections, including which song came next.",
        REVIEW + "OpenSearch",
    )
    q(
        "Open Stage 1. Show Three-way RRF.",
        "Out of 900 missing songs, the combined method found 107 in the first hundred. That’s 11.89 percent recall.",
        ONE,
    )
    q(
        "Open Stage 2. Compare Raw fusion with Normalized blend.",
        "Ranking the same songs raised top-ten hits from 31 to 41. The NDCG gain is uncertain. Getting the whole pair right is still the main weakness.",
        TWO,
    )
    q(
        "Switch to the Day 14 Timing PDF.",
        f"Local P95 was about {round(warm)} milliseconds for the known-song example. Remote search took longer. That’s the next engineering problem.",
    )
    links(
        ("Saved graph", GRAPH), ("AWS proof", EX78), ("Stage 1", ONE), ("Stage 2", TWO)
    )
    b.questions()
    return b.finish()


if __name__ == "__main__":
    target = Path(os.environ.get("PB_CUE_DRAFT", OUT))
    content = build()
    if target.exists():
        if target.read_bytes() != content:
            raise FileExistsError("Preserve prior presenter copy")
    else:
        with open(
            target, "xb", opener=lambda path, flags: os.open(path, flags, 0o600)
        ) as f:
            f.write(content)
