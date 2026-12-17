"""Render a presenter-only, linked walkthrough. No service calls or secret inputs.

On the prepared Mac, run with PYTHONPATH=artifacts/interim-review/tools and
.venv/bin/python scripts/presenter_guide.py. Optional PB_DEMO_NOTEBOOK and
PB_DEMO_FOLDER display the classroom resource and project folder on private pages.
"""

import csv
import os
import re
from io import BytesIO
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "output/pdf/Playlist-Bridge-Full-Walkthrough.local.pdf"
GH = "https://github.com/rayyanpasha89/playlist-bridge"
G = GH + "/blob/main/"
RUN = G + "experiments/results/sprint6_v1/"
REPORT = RUN + "REPORT.md#"
LOCAL = "http://127.0.0.1:"
DEMO = LOCAL + "8501/"
REVIEW = LOCAL + "8502/?section="
LIVE = LOCAL + "8504/?section="
AWS = "https://ap-south-1.console.aws.amazon.com/"
NEPTUNE = AWS + "neptune/home?region=ap-south-1#notebooks:"
SEARCH = AWS + "aos/home?region=ap-south-1"
EX77 = REPORT + "exp-77--live-opensearch"
EX78 = REPORT + "exp-78--private-graph"
EX79 = REPORT + "exp-79-and-exp-80--retrieval-and-controls"
EX81 = REPORT + "exp-81-and-exp-82--ranking-and-display-policy"
EX83 = REPORT + "exp-83--availability-caching-and-latency"
INK, MUTED, TEAL = "#122D42", "#41596B", "#006554"
RULE, MINT, BLUE, BRICK = "#CDDDDF", "#E5F5EE", "#EAF1F8", "#923F23"
BODY, BOLD, VOICE = "Helvetica", "Helvetica-Bold", "Times-Roman"
W, H, L = 660, 934, 36
R, WIDTH = W - L, W - 2 * L
N = 16


def display_name(key, fallback):
    val = os.getenv(key)
    if not val:
        return fallback
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,52}", val):
        raise ValueError("Invalid display name")
    return val


def data(name, key):
    path = ROOT / "experiments/results/sprint6_v1" / (name + ".csv")
    with path.open() as stream:
        return {r[key]: r for r in csv.DictReader(stream)}


class Guide:
    total = N
    footer_link = None

    def __init__(self):
        self.buffer = BytesIO()
        self.c = Canvas(self.buffer, pagesize=(W, H), invariant=1, pageCompression=1)
        self.c.setTitle("Playlist Bridge | Full professor walkthrough")
        self.c.setAuthor("Rayyan Pasha")
        self.c.setCreator("Playlist Bridge")
        self.c.setSubject(
            "Private speaker notes with clickable GitHub and classroom links"
        )
        self.i = 0
        self.y = 0
        self.step = 0
        self.ends = []

    def box(self, x, y, width, height, colour, radius=0):
        self.c.setFillColor(HexColor(colour))
        self.c.roundRect(x, H - y - height, width, height, radius, stroke=0, fill=1)

    def label(self, x, y, s, size=14, f=BODY, colour=INK, limit=None):
        if x + self.c.stringWidth(s, f, size) > (limit or R) + 0.05:
            raise ValueError((self.i, "line overflow", s))
        self.c.setFont(f, size)
        self.c.setFillColor(HexColor(colour))
        self.c.drawString(x, H - y, s)

    def target(self, ref, x, y, w, h):
        rect = (x, H - y - h, x + w, H - y)
        if isinstance(ref, int):
            self.c.linkRect("", f"stop{ref}", rect, relative=0, thickness=0)
        else:
            self.c.linkURL(ref, rect, relative=0, thickness=0)

    def close(self):
        if not self.i:
            return
        self.ends.append(round(self.y))
        self.box(L, H - 47, WIDTH, 1, RULE)
        self.label(L, H - 24, "CONTENTS", 11, BOLD, TEAL)
        self.target(1, L, H - 43, 82, 35)
        if self.i > 1:
            self.label(L + 98, H - 24, "<  Back", 11, BOLD, TEAL)
            self.target(self.i - 1, L + 90, H - 43, 70, 34)
        if self.footer_link:
            caption, ref = self.footer_link
            self.label(250, H - 24, caption, 11, BOLD, TEAL, R - 146)
            self.target(ref, 244, H - 43, 220, 34)
        else:
            self.label(260, H - 24, "PRIVATE PRESENTER COPY", 10, BOLD, MUTED)
        if self.i < self.total:
            self.label(R - 137, H - 24, "Next  >", 11, BOLD, TEAL)
            self.target(self.i + 1, R - 146, H - 43, 68, 34)
        self.label(R - 43, H - 24, f"{self.i:02} / {self.total}", 11, BOLD)
        self.c.showPage()

    def page(self, part, title, time):
        self.close()
        self.i += 1
        self.step = 0
        self.c.bookmarkPage(f"stop{self.i}")
        self.c.addOutlineEntry(f"{self.i:02}   {title}", f"stop{self.i}", level=0)
        self.box(0, 0, W, 6, TEAL)
        self.label(L, 34, "PLAYLIST BRIDGE     /     RAYYAN PASHA", 11, BOLD, TEAL)
        self.label(R - self.c.stringWidth(time, BOLD, 11), 34, time, 11, BOLD, MUTED)
        self.box(L, 48, WIDTH, 1, RULE)
        self.label(L, 73, part.upper(), 11.5, BOLD, BRICK)
        self.label(L, 110, title, 30, "Times-Bold")
        self.y = 126

    def links(self, *pairs):
        widths = [self.c.stringWidth(s, BOLD, 13) + 27 for s, _ in pairs]
        if sum(widths) + 9 * (len(pairs) - 1) > WIDTH:
            raise ValueError((self.i, "link overflow", widths))
        x = L
        for (s, ref), w in zip(pairs, widths):
            self.box(x, self.y, w, 32, TEAL if isinstance(ref, str) else INK, 6)
            self.label(x + 13, self.y + 21, s, 13, BOLD, "#FFFFFF")
            self.target(ref, x, self.y, w, 32)
            x += w + 9
        self.y += 49

    def line(self, s, size=15, font=BODY, col=INK, indent=0, after=10):
        lines = simpleSplit(s, font, size, WIDTH - indent)
        for l in lines:
            self.label(L + indent, self.y + size, l, size, font, col)
            self.y += size * 1.29
        self.y += after

    def section(self, title):
        self.y += 3
        self.line(title, 16, BOLD, TEAL, after=6)

    def action(self, title, body):
        self.step += 1
        self.box(L, self.y + 1, 24, 23, BLUE, 5)
        self.label(L + 7.6, self.y + 17, str(self.step), 13, BOLD, INK)
        self.line(title, 15.5, BOLD, INK, 34, 2)
        self.line(body, 15, BODY, INK, 34, 13)

    def panel(self, s, head="SAY THIS", note=False):
        pad = 16
        f, sz, lead = (BODY, 14, 18) if note else (VOICE, 19, 23)
        lines = simpleSplit(s if note else "“" + s + "”", f, sz, WIDTH - pad * 2)
        h = 45 + lead * len(lines)
        self.box(L, self.y, WIDTH, h, "#FCF0E7" if note else MINT, 8)
        self.label(L + pad, self.y + 21, head, 11, BOLD, BRICK if note else TEAL)
        for j, l in enumerate(lines):
            self.label(L + pad, self.y + 27 + sz + j * lead, l, sz, f)
        self.y += h + 15

    def note(self, head, s):
        self.panel(s, head, True)

    def table(self, header, rows, widths, highlight=(), links=(), size=14):
        assert sum(widths) == WIDTH
        for n, row in enumerate([header] + list(rows)):
            height = 30 if not n else 33
            bg = (
                INK
                if not n
                else MINT
                if n in highlight
                else "#F1F5F7"
                if n % 2
                else "#FFFFFF"
            )
            self.box(L, self.y, WIDTH, height, bg)
            x = L
            for j, (val, w) in enumerate(zip(row, widths, strict=True)):
                font = BOLD if not n or n in highlight or j == 0 else BODY
                col = "#FFFFFF" if not n else TEAL if (links or n in highlight) else INK
                self.label(
                    x + 10,
                    self.y + height - 10,
                    str(val),
                    12 if not n else size,
                    font,
                    col,
                    x + w - 3,
                )
                x += w
            if links and n:
                self.target(links[n - 1], L, self.y, WIDTH, height)
            self.y += height
        self.box(L, self.y, WIDTH, 0.8, RULE)
        self.y += 15

    def finish(self):
        self.close()
        assert self.i == self.total
        print("Content ends", self.ends, "footer starts", H - 47)
        if any(last > H - 47 for last in self.ends):
            raise ValueError("Check page length")
        self.c.save()
        return self.buffer.getvalue()


def make():
    b = Guide()
    p, links, step, say, note, table = (
        b.page,
        b.links,
        b.action,
        b.panel,
        b.note,
        b.table,
    )
    book = display_name(
        "PB_DEMO_NOTEBOOK", "the assigned Sprint 6 recommender Workbench"
    )
    folder = display_name("PB_DEMO_FOLDER", "your assigned capstone folder")
    raw = data("retrieval", "route")
    ranks = data("ranking", "policy")

    p(
        "Professor review   /   clickable guide",
        "Playlist Bridge, step by step",
        "SPRINT 6     /     DEC 17-18, 2026",
    )
    links(
        ("Open GitHub", GH),
        ("Open app", DEMO),
        ("Saved review", LOCAL + "8502/"),
        ("AWS setup", 3),
    )
    say(
        "Professor, what if I know which song I want to start with and which one I want to end with? I built Playlist Bridge to suggest the two songs in between.",
        "IF YOU ARE ALREADY PRESENTING, START HERE",
    )
    b.line(
        "Click a row to jump to that page. Green buttons open files or sites. Read the green speech boxes aloud. Keep these notes on your own screen.",
        15,
    )
    table(
        ("PAGE", "WHAT TO OPEN", "WHAT YOU WILL SHOW"),
        [
            ("02", "Recommendation app", "Exact settings and two song choices"),
            ("03", "AWS sign-in and setup", "Prepare privately before sharing"),
            ("04", "GitHub repository", "Where the work lives"),
            ("05", "Data preparation", "Dates, missing songs and training"),
            ("06 - 07", "Amazon OpenSearch", "BM25, vectors and a live read"),
            ("08 - 09", "Amazon Neptune", "Saved counts and a live graph path"),
            ("10", "Stage 1", "Which songs made the first 100?"),
            ("11", "Stage 2", "Did the same songs move up?"),
            ("12", "Stage 3", "One real example and artist variety"),
            ("13", "Working app", "Explain a recommendation on screen"),
            ("14", "New research", "Different test cases and a cold input"),
            ("15 - 16", "Wrap-up and questions", "What worked, what failed, backup"),
        ],
        [80, 215, 293],
        links=[2, 3, 4, 5, 6, 8, 10, 11, 12, 13, 14, 15],
        size=13.4,
    )
    b.line(
        "Short on time? Show the app, then pages 5, 8, 10 and 11. Finish with the closing lines on page 15. Use saved results if AWS is unavailable.",
        14,
        BOLD,
        TEAL,
    )

    p(
        "Private setup   /   before screen sharing",
        "Set up the two songs",
        "ALLOW 1 MINUTE",
    )
    links(
        ("Open local app", DEMO),
        ("Open saved review", LOCAL + "8502/"),
        ("Jump to demo", 13),
    )
    step(
        "On your Mac, open the app and expand the left sidebar.",
        "If the sidebar is hidden, use the arrow in the upper left. Leave the popularity-only switch off. Wait for the catalog and model to load.",
    )
    table(
        ("CONTROL", "SELECT OR ENTER"),
        [
            ("Non-personalized · popularity only", "Off"),
            ("Demo mode", "Reference"),
            ("Recommendation model", "Neural + collaborative + semantic"),
            ("Candidates per slot", "100"),
            ("Artist diversity penalty", "0.25"),
            ("Compare with opening-track baseline", "Checked"),
            ("Opening track", "Type Radiohead and press Return"),
            ("Select track on the left", "Fake Plastic Trees by Radiohead"),
            ("Destination track", "Type Coldplay and press Return"),
            ("Select track on the right", "The Scientist by Coldplay"),
        ],
        [287, 301],
        highlight=(3, 8, 10),
        size=13.8,
    )
    step(
        "Click Generate bridges once.",
        "Look for Bridge 1. Leave it open for page 13. If the button is grey, choose a different song in each Select track box. Do not click the thumbs.",
    )
    note(
        "WHICH MODEL AM I USING?",
        "The default is frozen warm-v1. It combines a neural network called an MLP, overlap between playlist creators’ choices, and Last.fm tags. The newer experiment is a different mode.",
    )

    p(
        "Private setup   /   keep sign-in off screen",
        "Prepare AWS and the saved backup",
        "BEFORE THE TALK",
    )
    links(
        ("Neptune in Mumbai", NEPTUNE),
        ("OpenSearch console", SEARCH),
        ("Saved data", LOCAL + "8502/"),
    )
    step(
        "Keep this PDF on a second screen or your phone.",
        "Share only the demo window. Close notifications. Open the PDF on this Mac to use local links. Keep the saved review open in a separate browser tab.",
    )
    step(
        "Sign in privately using the instructor’s AWS console link.",
        "Choose IAM user. Keep the supplied account ID. If empty, use the ID from the class sheet. Use your assigned Neptune console username and password. Complete MFA only if prompted. Click Sign in.",
    )
    step(
        "Choose Asia Pacific (Mumbai) in the region menu.",
        "In the AWS search bar type Neptune. Open Amazon Neptune, then Notebooks. Look only for "
        + book
        + ". Use page 9 for the graph.",
    )
    step(
        "Prepare the read-only search helper during classroom hours.",
        "Try Live search on page 7 first. If closed, in Finder press Command + Shift + G. Enter the folder below. Press Return. Double-click Open-Classroom-Review.command once. Keep Terminal private.",
    )
    b.line(
        "~/playlist-bridge/artifacts/interim-review", 16, "Courier-Bold", TEAL, 34, 12
    )
    step(
        "Open the live search link on page 7.",
        "Check for “Classroom reads available on request”. If it says “Saved classroom results”, carry on with the saved version. The search helper uses its own settings. No login values belong in a song field.",
    )
    note(
        "CLASSROOM HOURS AND BOUNDARIES",
        "Weekdays, 9 AM to 7 PM IST through December 18, 2026. The Workbench can stop after 60 idle minutes. No new service, upload, loader, permission change or shared-directory browsing is needed.",
    )

    p(
        "Stop 1   /   start sharing here",
        "Walk through the GitHub repo",
        "ABOUT 45 SECONDS",
    )
    links(
        ("Repository", GH),
        ("README", G + "README.md"),
        ("Data schema", G + "SCHEMA.md"),
        ("Experiments", G + "experiments/registry.csv"),
    )
    step(
        "Open Repository. Leave the branch on main.",
        "Show the project name. Scroll just enough to show the folder list. Use Command + Plus to enlarge the text. Click a row below if the professor wants to see inside.",
    )
    say(
        "I built this as a solo project. I’ll follow one recommendation from the original playlists all the way to the five suggestions on the screen."
    )
    folders = [
        ("data_pipeline", "Read songs, preserve order and clean the data."),
        ("retrieval", "Find possible songs for each missing position."),
        ("models", "Train and compare ways of scoring songs."),
        ("deployment", "Connect to OpenSearch and Neptune."),
        ("reranking", "Choose the order and reduce repeated artists."),
        ("evaluation", "Define how I count correct answers."),
        ("experiments", "Keep measured results, including failed ideas."),
        ("app", "Let someone choose songs and see the reasons."),
        ("tests", "Check that changes preserve the rules."),
    ]
    table(
        ("OPEN THIS FOLDER", "WHAT IT DOES"),
        folders,
        [160, 428],
        links=[GH + "/tree/main/" + r[0] for r in folders],
        size=14,
    )
    step(
        "Open Data schema. Stop at Identities and time.",
        "Point to Playlist, Position and Training window. A position keeps its original place in a playlist. One example has four songs in order.",
    )
    b.line(
        "Use GitHub for the published course work. The newer experiments on page 14 are on this Mac.",
        14,
        BOLD,
        TEAL,
    )

    p(
        "Stop 2   /   data preparation",
        "Show what the model could learn",
        "ABOUT 1 MINUTE",
    )
    links(
        ("Split code", G + "data_pipeline/aotm.py#L76-L117"),
        ("Data preparation", REVIEW + "Data%20preparation"),
        ("Audit", G + "docs/day11_data_report.md#lineage-and-leakage"),
    )
    step(
        "Click Split code. Point to lines 93 to 98, then 112 to 114.",
        "Find the check that skips non-training playlists. Below it, each segment is processed separately. The model never jumps across an unknown song.",
    )
    step(
        "Open Data preparation. Show the First and Last columns.",
        "Read the final training time and first validation time. Then compare validation and test. The source has no timezone attached.",
    )
    table(
        ("SPLIT", "PLAYLISTS", "FIRST DATE AND TIME", "LAST DATE AND TIME"),
        [
            ("Training", "70,940", "20 Jan 1998   00:00", "13 Dec 2004   13:51"),
            ("Validation", "15,201", "13 Dec 2004   14:34", "09 Aug 2006   00:25"),
            ("Test", "15,202", "09 Aug 2006   01:30", "17 Jun 2011   14:38"),
        ],
        [100, 98, 195, 195],
        size=14,
    )
    say(
        "I sorted 101,343 playlists by date. I learned from the oldest ones and kept later ones aside. If the list says A, unknown song, then D, I never teach the model that D came straight after A."
    )
    step(
        "Point below the table. Open Audit if asked for proof.",
        "622,152 of 1,393,651 training positions had IDs. Removing 1,169 repeated windows left 80,161 different four-song examples. The audit found zero missing or duplicate playlist IDs.",
    )
    b.line(
        "Art of the Mix supplies playlists. The Million Song Dataset supplies song details. Last.fm supplies tags. Of 85,051 training songs, 84,758 matched metadata and 67,606 had positive tags. I kept 913,402 metadata-only songs separate.",
        14.3,
        BODY,
        MUTED,
    )

    p(
        "Stop 3   /   GitHub implementation",
        "Show both kinds of search",
        "ABOUT 45 SECONDS",
    )
    links(
        ("Index mapping", G + "deployment/day11/search.py#L44-L75"),
        ("Mapping JSON", G + "experiments/results/day11_stage1_v1/mapping.json"),
        ("Bulk code", G + "deployment/day11/search.py#L463-L481"),
        ("Search code", G + "deployment/day11/search.py#L127-L168"),
    )
    step(
        "Click Index mapping. Point at lines 44 to 49 and line 74.",
        "The text fields use pb_bm25. Show k1 = 1.2 and b = 0.75. The analyzer lowercases words and handles accents. Artist and title are the two fields used for this example.",
    )
    say(
        "If I type Radiohead, BM25 looks for matching words. That is useful when I know the artist or part of a song title."
    )
    step(
        "Point at lines 57 to 65. Click Mapping JSON for the number.",
        "Find embedding, knn_vector, dimension 128, hnsw, faiss and innerproduct. HNSW is a shortcut for finding nearby vectors quickly. The same document holds the text and the vector.",
    )
    say(
        "My neural network represents each song with 128 numbers. It uses the first and last songs to predict what might fit each gap. Vector search can find a fit even if the titles share no words."
    )
    step(
        "Open Bulk code and point to batches and inspect.",
        "I sent songs in small groups and checked the final count. This shows the implementation. Do not execute ingestion. Click Search code to show lexical at line 127 and vector at line 163.",
    )
    note(
        "IF ASKED ABOUT THE FOUR BM25 TESTS",
        "A uses artist and title. B adds release. C adds tags. D gives the fields different weights. They are four searches on the same index. I chose inner product to keep the model’s original scoring rule.",
    )
    links(
        ("Four field choices", G + "deployment/day11/search.py#L16-L22"),
        ("Neural query code", G + "deployment/day11/catalog.py#L55-L62"),
        ("Next / show AWS", 7),
    )

    p("Stop 4   /   AWS OpenSearch", "Run a read-only search", "ABOUT 1 MINUTE")
    links(
        ("Live search", LIVE + "OpenSearch"),
        ("Saved settings", REVIEW + "OpenSearch"),
        ("AWS results", EX77),
        ("Private setup", 3),
    )
    step(
        "Open the live search tab prepared on page 3.",
        "In the Walkthrough sidebar select OpenSearch. If you see the saved-run message or the page does not load, go straight to Saved settings. The AWS Domains screen is optional and may deny access.",
    )
    table(
        ("FIELD ON THE LIVE FORM", "WHAT TO FILL IN"),
        [
            ("Opening artist or title", "Radiohead"),
            ("Destination artist or title", "Coldplay"),
            ("Button", "Run read-only search  /  click once"),
        ],
        [275, 313],
        size=14,
    )
    step(
        "Wait for Verified at and read the actual time.",
        "On Dec 17 at 09:00 IST the live check found 85,051 on version 2.19.0. Expand Actual index settings and mapping. Show BM25 and embedding. Keep the private index name out of the shared view.",
    )
    step(
        "Scroll to the two result tables.",
        "Read one artist and song in BM25 matches for the opening. Then point to HNSW suggestions for the first gap. The first text match for each artist sets the two endpoints. They may differ from your app selections.",
    )
    say(
        "Here are the word matches. Here are the model’s suggestions for the first gap. I exclude the two songs we started with. These two scores are on different scales, so I compare ranks."
    )
    note(
        "IF THE LIVE CHECK FAILS",
        "Click Saved settings, then AWS results. Point to the warm row under EXP-77. Say “These are the saved classroom measurements. We verified 85,051 documents and 85,051 vectors.” Skip any permission error. Do not retry ingestion.",
    )

    p(
        "Stop 5   /   GitHub and saved AWS evidence",
        "Explain what the graph means",
        "ABOUT 45 SECONDS",
    )
    links(
        ("Graph export", G + "data_pipeline/graph_export.py#L67-L84"),
        ("Saved diagram", REVIEW + "Neptune"),
        ("AWS record", EX78),
        ("Live path", 9),
    )
    step(
        "Click Graph export. Point to the four types of dots.",
        "Lines 67 to 74 create tracks, playlist creators, artists and tags. Lines 76 to 82 create arrows between them. Four files plus five relationship files make nine CSVs.",
    )
    step(
        "Open Saved diagram. Select Neptune and scroll down.",
        "Point to a Track. Follow one arrow and read the label. The diagram groups all songs under one type. A loop means that one song can lead to another song.",
    )
    table(
        ("ARROW", "HOW TO READ IT", "COUNT"),
        [
            ("NEXT_TRACK", "A song came immediately after another.", "290,087"),
            ("SKIP_TRACK", "One known song was between the two.", "149,148"),
            ("SELECTED", "A playlist creator chose a song.", "541,138"),
            ("PERFORMED_BY", "This is the song’s artist.", "84,758"),
            ("HAS_TAG", "This tag describes the song.", "1,803,185"),
        ],
        [155, 328, 105],
        highlight=(1,),
        size=13.6,
    )
    say(
        "Song order matters. I look forward from the first song and backward from the last. These arrows describe playlist order. I don’t have a record of what anyone actually played or skipped."
    )
    step(
        "Click AWS record and locate EXP-78.",
        "Point to LOAD_COMPLETED, 175,722 vertices and 2,868,316 edges. All 900 checks matched the local order and weights. This is the earlier verification of our own part of the graph.",
    )
    links(
        ("Team scope conversion", G + "deployment/day11/graph.py#L152-L181"),
        ("Count and parity code", G + "deployment/day11/workbench.py#L310-L346"),
    )

    p(
        "Stop 6   /   AWS Neptune   /   private navigation",
        "Show a live graph in Workbench",
        "ALLOW 1-2 MINUTES",
    )
    links(
        ("Mumbai Notebooks", NEPTUNE),
        ("Copy from helper", LIVE + "Neptune"),
        ("Saved graph", REVIEW + "Neptune"),
        ("Sign-in help", 3),
    )
    step(
        "Pause sharing. Open Mumbai Notebooks.",
        "In Amazon Neptune choose Notebooks. Locate only "
        + book
        + ". If InService, select Open JupyterLab. If it is starting, wait. If stopped or unclear, use the saved graph for this talk.",
    )
    step(
        "Go straight to " + folder + ".",
        "Use the assigned graph notebook with a kernel that supports Gremlin. Select a blank code cell. If needed, choose the plus button to insert an empty cell. Leave any loader cells alone.",
    )
    step(
        "Copy only Bounded graph path.",
        "In the private helper select Neptune. Scroll to Bounded graph path and click the copy icon on that one block. Keep the first line, %%gremlin. If the helper is unavailable, use the prepared text file below.",
    )
    b.line(
        "~/playlist-bridge/artifacts/interim-review/Graph-Cell.txt",
        14.4,
        "Courier-Bold",
        TEAL,
        34,
        10,
    )
    step(
        "Paste with Command + V. Press Shift + Enter once.",
        "If using the file, open Graph-Cell.txt in the page 3 folder. Press Command + A and Command + C before pasting. Check for limit(8) and path(). Never use Run All.",
    )
    step(
        "Select Graph in the output. Share just the result.",
        "Hide the file browser and private identifiers. Point to one arrow. A table of paths is valid if the graph view is missing. This one query shows up to eight connections from a single song.",
    )
    say(
        "Here is one song and some of its connections. I’m reading a small part of our graph. The totals I showed earlier came from a separate count."
    )
    note(
        "IF THE KERNEL OR SESSION FAILS",
        "Return to Saved graph. Say “This is the saved diagram from our earlier AWS verification.” Do not upload a notebook, resubmit the loader or run a query across the class graph.",
    )

    p(
        "Stop 7   /   Day 12   /   candidate generation",
        "How many songs did I find?",
        "ABOUT 1 MINUTE",
    )
    links(
        ("Stage 1 table", REVIEW + "Stage%201"),
        ("GitHub results", EX79),
        ("Retrieval CSV", RUN + "retrieval.csv"),
        ("Fusion code", G + "deployment/sprint/scorecard.py#L178-L203"),
    )
    step(
        "Click Stage 1 table. Point to Hits and Recall@100.",
        "Each of 450 validation playlists has two hidden songs. For each gap I check whether the correct song made its own list of 100. I keep all 900 positions in the denominator, including 64 outside the catalog.",
    )
    scores = [
        ("MostPop", "cornac_mostpop"),
        ("BM25 / artist and title", "A"),
        ("Vector search / HNSW", "ann"),
        ("Directed graph", "graph"),
        ("Three-way RRF", "A+ann+graph"),
        ("Warm-v1 / local reference", "frozen_k100"),
    ]
    table(
        ("METHOD", "HITS OUT OF 900", "RECALL@100"),
        [
            (name, raw[k]["hits100"], f"{float(raw[k]['recall100']):.2%}")
            for name, k in scores
        ],
        [276, 166, 146],
        highlight=(3, 5),
        size=14.5,
    )
    say(
        "The three searches together found 107 of the 900 hidden songs. That’s 11.89 percent recall. Vector search alone found 112. Combining the lists brought in 33 correct songs but pushed out 38 others."
    )
    step(
        "Point to Warm-v1, then open GitHub results.",
        "The local reference found 158. It combines the neural model, curator overlap and tags. It is a different recipe. In the public table A means artist and title, ann means vector search and A+ann+graph means all three.",
    )
    note(
        "WHAT DOES RRF MEAN?",
        "Reciprocal rank fusion gives each song 1 divided by (60 + its rank) on each list and adds the points. Stage 2 can move up only the 107 answers that survived. The graph was replayed locally and checked separately in Neptune.",
    )

    p(
        "Stop 8   /   Day 13   /   identical candidates",
        "Did better songs move up?",
        "ABOUT 1 MINUTE",
    )
    links(
        ("Stage 2 table", REVIEW + "Stage%202"),
        ("Same-list check", G + "deployment/sprint/scorecard.py#L200-L218"),
        ("Ranking code", G + "reranking/sprint.py#L75-L108"),
        ("Results", EX81),
    )
    step(
        "Open Same-list check and point at lines 200 to 217.",
        "900 positions times 100 candidates gave 90,000 entries. The code records a fingerprint and checks that no method smuggles in a new song.",
    )
    step(
        "Open Ranking code. Show the weights on lines 92 and 93.",
        "35% neural model, 30% playlist creators, 15% tags, 10% Cornac and 10% original rank. I scale the inputs first and redistribute missing weights.",
    )
    ids = [("Raw fusion", raw["A+ann+graph"])] + [
        (l, ranks[k])
        for l, k in (
            ("After pair decoding", "stage1"),
            ("Cornac BPR", "cornac_bpr"),
            ("Neural", "neural"),
            ("Normalized blend", "blend"),
            ("Logistic stack", "logistic"),
            ("Blend + artist MMR", "mmr"),
        )
    ]
    table(
        ("STAGE 2 TABLE", "HITS@10", "PRECISION@10", "NDCG@10"),
        [
            (
                l,
                r["hits10"],
                f"{float(r['precision10']):.6f}",
                f"{float(r['ndcg10']):.6f}",
            )
            for l, r in ids
        ],
        [211, 101, 144, 132],
        highlight=(1, 5),
    )
    say(
        "I kept the same candidates and changed their order. From Raw fusion to Normalized blend, top-ten hits rose from 31 to 41. NDCG gives more credit for an answer near the top. It rose from 0.0209 to 0.0246. The gain is still uncertain."
    )
    b.line(
        "Click Stage 2 table for both rows. On GitHub the 31 is above the table. Its stage1 row already forms pairs and has 29.",
        14,
        BOLD,
        TEAL,
    )

    p(
        "Stop 9   /   Stage 3 and one saved example",
        "Follow one song to first place",
        "ABOUT 1 MINUTE",
    )
    links(
        ("Open Stage 2 again", REVIEW + "Stage%202"),
        ("Artist variety code", G + "retrieval/release_policy.py#L51-L65"),
        ("Display results", EX81),
    )
    step(
        "Stay in Stage 2 and scroll down.",
        "Expand Trace one example from retrieval to display. Wait for Example 1 of 450. These are saved classroom results, separate from your song choices.",
    )
    step(
        "Point to row 1, then S1 below First alternative.",
        "A and D are fixed. S1 and S2 are anonymous song labels. Read the ranks below from left to right. A smaller number is better. A dash means the song did not appear on that list.",
    )
    table(
        ("SONG", "BM25", "HNSW", "NEXT TRACK", "FUSED", "NEW RANK"),
        [
            ("S1", "-", "14", "2", "2", "1"),
            ("S2", "88", "16", "-", "6", "1"),
        ],
        [75, 78, 80, 129, 96, 130],
        highlight=(1,),
        size=15,
    )
    say(
        "S1 came 14th in vector search and second in the graph. Combining the lists put it second. After ranking it came first for that gap. That explains the choice."
    )
    step(
        "Read row 1’s counts, then point to row 2’s original rank.",
        "2 / 0 / 0 means we saw the first transition twice and the other two zero times. The second alternative was originally seventh. MMR can move a different combination of artists higher.",
    )
    say(
        "Artist variety rose from 0.464 to 0.640. Of 450 playlists, 18 showed a correct song, up from 17. We still missed every exact pair on this sample."
    )
    b.line(
        "Ten playlists gained a match and nine lost one. Artist exposure was still concentrated. More variety within one screen does not prove fairness.",
        14,
        BOLD,
        TEAL,
    )

    p(
        "Stop 10   /   local working application",
        "Show the two middle songs",
        "ABOUT 1 MINUTE",
    )
    links(
        ("Recommendation app", DEMO),
        ("Exact fields", 2),
        ("Reference code", G + "retrieval/release_policy.py#L25-L38"),
        ("MMR code", G + "reranking/sprint.py#L157-L170"),
    )
    step(
        "Return to the prepared Reference tab.",
        "If you opened a fresh tab, use page 2 first. In Bridge 1 read the four names from left to right. Point at Suggested 1 and Suggested 2. Read the actual two suggested names aloud.",
    )
    say(
        "I start with Fake Plastic Trees and finish with The Scientist. These two middle songs are the ones the system picked. Each row gives me a different way to get from the first song to the last."
    )
    step(
        "Click Why these candidates? under Bridge 1.",
        "Pick one suggested song. Show Evidence channel, Channel rank and Candidate rank. A smaller rank is better. Read its observed transition counts. Zero means I never saw that step in training.",
    )
    step(
        "Scroll past Bridge 5 to Opening-only comparison.",
        "Compare one row with Bridge 1. The opening-only method ignores the destination when scoring. A different answer alone does not prove better listening quality. Leave optional feedback untouched.",
    )
    step(
        "Optional. Show the heavy ranker in a separate app tab.",
        "Set Demo mode to Sprint cascade. Select the same two tracks again if needed. Set Reranking strategy to mmr. Click Rank bridges once. Expand Ranking evidence under row 1. Point to MLP, Curators, Tags, Cornac and RRF.",
    )
    note(
        "SAY EXACTLY WHERE THIS RAN",
        "“This screen is the local demo. We measured OpenSearch and checked Neptune separately.” The Sprint demo on this Mac uses exact neural retrieval and the local training graph. Keep the published scores on the results tab.",
    )

    p(
        "Optional extension   /   separate development evidence",
        "Show what changed in my research",
        "ALLOW 1 MINUTE",
    )
    links(
        ("New experiments", REVIEW + "New%20experiments"),
        ("Local app", DEMO),
        ("Reference controls", 2),
    )
    step(
        "Open New experiments. Compare within each sample.",
        "These are two different groups of 1,000 validation playlists each. Show the Recall@100 column. The new approach starts with more playlist and artist evidence and learns which candidates to keep.",
    )
    table(
        ("SAMPLE", "WARM-V1", "CHALLENGER", "CHANGE"),
        [
            ("First 1,000", "11.00%", "15.85%", "+4.85 points"),
            ("Next 1,000", "12.60%", "16.05%", "+3.45 points"),
            ("Together", "11.80%", "15.95%", "+4.15 points"),
        ],
        [155, 132, 149, 152],
        highlight=(3,),
    )
    say(
        "The new version found more individual songs in both groups. But it recovered the exact pair in order only four times out of 2,000. That’s why I’m keeping it as an experiment."
    )
    step(
        "If asked, run the experimental version in the local app.",
        "Choose Quality experiment. Keep the same two songs. Leave Use the fifth bridge for discovery when possible off. Click Find bridges. Expand Evidence for bridge 1. Show which channels found each song.",
    )
    step(
        "To show a new song, choose Cold start.",
        "Leave Build an ordered bridge off. Keep the prefilled Artist and title for a new track. If blank, type an example such as New artist piano. Leave Use popularity only off and click Find tracks. Read the displayed reason.",
    )
    b.line(
        "Now switch Use popularity only on and click Find tracks again. The app uses training popularity when details are missing. The suggestions are known songs. I never invent a new song’s listening history.",
        14.5,
        BODY,
        INK,
        34,
        10,
    )
    b.line(
        "Return to Reference. Keep the new results separate from the original 450 and the protected test.",
        14,
        BOLD,
        TEAL,
    )

    p(
        "Finish   /   what I learned",
        "Close with the real limitations",
        "ABOUT 40 SECONDS",
    )
    links(
        ("Latency evidence", EX83),
        ("Model card", G + "docs/model_card_warm_v1.md"),
        ("Tests", GH + "/tree/main/tests"),
        ("Registry", G + "experiments/registry.csv"),
    )
    step(
        "Open Latency evidence. Show EXP-83 and the p95 column.",
        "I measured 200 requests after the first on each app route. About 95 out of 100 finished in this time or less. The routes used different methods.",
    )
    table(
        ("SAVED MEASUREMENT", "WARM P95", "SCOPE"),
        [
            ("Local neural and graph", "37.07 ms", "Local backend"),
            ("Live search and local graph", "531.06 ms", "Hybrid backend"),
            ("Neptune neighbours", "44.43 ms", "Separate Workbench probe"),
        ],
        [224, 112, 252],
        size=13.7,
    )
    say(
        "Remote search with a local graph took about half a second at P95. I missed my 150 millisecond target. I still need to time both services together in the private network."
    )
    step(
        "Return to the app and leave one bridge visible.",
        "Only warm-v1 has a protected score. On 1,000 test queries, Recall@100 was 9.95% and exact pairs in the top five were zero. Open Model card if asked.",
    )
    say(
        "I can explain each choice. Getting both songs in the right order is still hard. A playlist gives me one answer. I need listeners to tell me whether they prefer the alternatives.",
        "CLOSING LINES",
    )
    b.section("Ask for one piece of feedback")
    b.line(
        "“For my final defense, would you like me to spend more time showing where songs drop out, or showing how the two AWS services work?”",
        17,
        VOICE,
    )
    b.line(
        "Stop sharing before signing out of AWS. Leave shared services and data unchanged.",
        14,
        BOLD,
        TEAL,
    )

    p(
        "Keep nearby   /   short answers and recovery",
        "If the professor interrupts",
        "QUESTIONS AND BACKUP",
    )
    links(
        ("Data", LOCAL + "8502/"),
        ("Search", REVIEW + "OpenSearch"),
        ("Graph", REVIEW + "Neptune"),
        ("Stage 1", REVIEW + "Stage%201"),
        ("Stage 2", REVIEW + "Stage%202"),
        ("App", DEMO),
    )
    step(
        "Which model are you using?",
        "Warm-v1 uses a neural network, shared playlist creators and tags. For the Day 13 comparison I added Cornac and the original search rank. The later model uses gradient boosting to improve the shortlist.",
    )
    step(
        "Why is precision so small?",
        "Each position has one known answer and ten guesses. 41 correct answers divided by 9,000 choices gives 0.00456 precision. We hit 41 of 900 positions, or 4.56%. Those are different denominators.",
    )
    step(
        "What is NDCG? Say the letters N-D-C-G.",
        "It rewards finding the song earlier. First place earns 1, third place earns 0.5 and outside the first ten earns zero. I average the scores. The paired 95% interval for the blend’s change included zero.",
    )
    step(
        "How can vector agreement be 99.90% if recall is low?",
        "That compares the fast vector search with the exact model’s top 100. Both searches can agree and still miss the song on the original playlist.",
    )
    step(
        "Where did the pairs disappear?",
        "Out of 450, both songs were available for 390. The combined lists found both for 83. Only 24 kept both in the first 100 per gap. Five reached the pair shortlist and none appeared in the displayed five.",
    )
    step(
        "What did Cornac do?",
        "It learned from the songs playlist creators actually selected. Cornac BPR alone found 13 top-ten hits. The blended method found 41. I did not invent ratings.",
    )
    note(
        "IF ANY TAB FAILS",
        "Say “I’ll show the saved run and explain how I verified it.” Use the buttons above. If the local pages also fail, the tables on pages 5, 8, 10 and 11 work offline. Avoid repeated sign-ins, uploads or reloading data.",
    )
    links(
        ("Cornac source", G + "models/sprint_bpr.py#L17-L36"),
        ("Saved AWS report", RUN + "REPORT.md"),
        ("Main menu", 1),
    )
    return b.finish()


if __name__ == "__main__":
    result = make()
    DEST.parent.mkdir(parents=True, exist_ok=True)
    if DEST.exists():
        if DEST.read_bytes() != result:
            raise FileExistsError("A different presenter PDF exists. Preserve it.")
    else:
        with open(DEST, "xb", opener=lambda p, f: os.open(p, f, 0o600)) as out:
            out.write(result)
