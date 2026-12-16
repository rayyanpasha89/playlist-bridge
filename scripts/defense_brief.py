"""Render the two-page defense brief with optional ReportLab 5.1.3 and public totals."""

import csv
import json
from io import BytesIO
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "experiments/results"
OUT = ROOT / "output/pdf/Playlist-Bridge-Defense-Brief.pdf"
W, H = A4
LEFT, RIGHT = 41, W - 41
NAVY, GREEN, MUTED, HAIR = "#122F42", "#006D5A", "#405D6B", "#CEDBD9"
BOLD, ROMAN, DISPLAY = "Helvetica-Bold", "Helvetica", "Times-Bold"


def read(name):
    return json.loads((RESULTS / name).read_text())


def build():
    out = BytesIO()
    c = Canvas(out, pagesize=A4, invariant=1)
    c.setTitle("Playlist Bridge | Defense brief")
    c.setAuthor("Rayyan Pasha")
    c.setSubject("Two-song bridge retrieval, ranking, exposure and deployment evidence")

    def line(x, y, s, size=10, font=ROMAN, color=NAVY, right=False):
        width = c.stringWidth(s, font, size)
        lo = x - width if right else x
        if lo < LEFT - 0.5 or lo + width > RIGHT + 0.5:
            raise ValueError(f"Line extends beyond margin: {s}")
        c.setFillColor(HexColor(color))
        c.setFont(font, size)
        c.drawString(lo, H - y, s)

    def rule(y):
        c.setStrokeColor(HexColor(HAIR))
        c.setLineWidth(0.6)
        c.line(LEFT, H - y, RIGHT, H - y)

    def page(n, title, subtitle):
        line(LEFT, 38, "PLAYLIST BRIDGE    /    SPRINT 6", 9, BOLD, GREEN)
        line(RIGHT, 38, "RAYYAN PASHA     /     18 DEC 2026", 9, BOLD, MUTED, True)
        rule(50)
        line(LEFT, 91, title, 26, DISPLAY)
        line(LEFT, 112, subtitle, 11)
        rule(788)
        line(
            LEFT,
            806,
            "Solo capstone   /   Evidence through 16 Dec 2026   /   AI-assisted implementation and analysis",
            8.6,
            ROMAN,
            MUTED,
        )
        line(RIGHT, 806, f"{n}   /   2", 9, BOLD, GREEN, True)

    def section(y, title):
        line(LEFT, y, title, 14, BOLD)

    def table(y, labels, columns, rows):
        for j, row in enumerate([labels, *rows]):
            top = y + j * 23
            for i, (x, text) in enumerate(zip(columns, row, strict=True)):
                line(
                    x,
                    top,
                    text,
                    9 if not j else 10.2,
                    BOLD if not j or not i else ROMAN,
                    GREEN if not j else NAVY,
                    right=bool(i),
                )
            rule(top + 7)

    def note(y, title, rows):
        c.setFillColor(HexColor("#E9F4F0"))
        c.roundRect(
            LEFT,
            H - y - 30 - 15 * len(rows),
            RIGHT - LEFT,
            30 + 15 * len(rows),
            6,
            fill=1,
            stroke=0,
        )
        line(LEFT + 12, y + 18, title, 10.5, BOLD, GREEN)
        for j, row in enumerate(rows):
            line(LEFT + 12, y + 34 + j * 15, row, 10)

    quality = read("quality_v1/curator_sensitivity.json")["groups"]["all"]["playlist"]
    p = read("quality_v1/stage_losses.json")["pairs"]
    vis = read("quality_v1/visibility.json")["groups"]["all"]
    page(
        1,
        "Finding a song is easier than finding a pair",
        "Choose an opening and destination song. The app proposes five ordered, two-song bridges.",
    )
    section(151, "The challenger recovered 166 more positions out of 4,000")
    line(
        LEFT,
        169,
        "Two same-period validation samples, 2,000 playlists. The unit for joint and exact recovery is a playlist.",
        10,
        ROMAN,
        MUTED,
    )
    rows = []
    for key, title, percent in [
        ("recall", "Position recall at 100", True),
        ("joint", "Both retained at 100", True),
        ("ndcg10", "NDCG at 10", False),
    ]:
        r = quality[key]

        def value(a, is_percent=percent):
            return f"{100 * a:.2f}%" if is_percent else f"{a:.5f}"

        diff = f"+{100 * r['delta']:.2f} pp" if percent else f"+{r['delta']:.5f}"
        lo, hi = r["ci95"]
        bounds = (
            f"{100 * lo:.2f} to {100 * hi:.2f} pp"
            if percent
            else f"{lo:.5f} to {hi:.5f}"
        )
        rows.append((title, value(r["reference"]), value(r["boost"]), diff, bounds))
    table(
        198,
        ("Metric", "Warm-v1", "Challenger", "Change", "95% interval"),
        [LEFT, 239, 331, 418, RIGHT],
        rows,
    )
    line(
        LEFT,
        291,
        "2,000 paired resamples of 1,131 curator names. pp = percentage points. The samples share 239 names.",
        9,
        ROMAN,
        MUTED,
    )
    section(330, "Where did the exact answers disappear?")
    line(
        LEFT,
        348,
        "First validation sample only. Each row counts playlists where both songs survived in their correct positions.",
        9.8,
        ROMAN,
        MUTED,
    )
    stages = [
        ("n", "Starting playlists"),
        ("known", "Both songs in the catalog"),
        ("union", "Both found by retrieval"),
        ("boost100", "Retained at 100 per position"),
        ("shortlist100", "In 100 shortlisted pairs"),
        ("mmr5", "Exact pair among five"),
    ]
    for i, (k, label) in enumerate(stages):
        y = 380 + i * 25
        line(LEFT, y, label, 10, BOLD if i in (2, 5) else ROMAN)
        c.setFillColor(HexColor("#E4EBEF"))
        c.rect(205, H - y - 1, 285, 9, stroke=0, fill=1)
        c.setFillColor(HexColor(GREEN if i in (2, 5) else "#547992"))
        c.rect(205, H - y - 1, 285 * p[k] / p["n"], 9, stroke=0, fill=1)
        line(RIGHT, y, f"{p[k]:,}", 11, BOLD, NAVY, True)
    line(
        LEFT,
        536,
        "All 72 retained pairs were constructed. The shortlist then lost 59. Perfect final choices could recover 13.",
        10,
    )
    note(
        558,
        "Could rearranging the displayed tracks fix it?",
        [
            f"Second sample, 1,000 playlists. At least one correct position appeared in {vis['boost']['by_5']} challenger displays and",
            f"{vis['reference']['by_5']} reference displays. The change was +1.00 pp, with a 95% interval from -0.19 to +2.24 pp.",
            "Only three challenger displays contained both songs anywhere. Two were exact and one was reversed.",
        ],
    )
    section(671, "Decision for the defense")
    line(
        LEFT,
        693,
        "Preserve warm-v1 and show the challenger as a development result. Across 1,171 playlists where",
    )
    line(
        LEFT,
        708,
        "both hidden artists differed from both endpoints, neither system displayed an exact pair. A listener",
    )
    line(
        LEFT,
        723,
        "might prefer a different sequence. The blinded pilot awaits authorization and has zero responses.",
    )
    line(
        LEFT,
        763,
        "Sources    EXP-84, 85, 92, 103 and 106   /   quality_v1   /   Technical report, sections 4-6",
        9,
        ROMAN,
        MUTED,
    )
    c.showPage()
    page(
        2,
        "What changed at each stage?",
        "The classroom benchmark uses 450 playlists and 900 hidden positions, including 64 cold misses.",
    )
    section(
        151, "1    Retrieve candidates with text, learned vectors and directed links"
    )
    line(
        LEFT,
        172,
        "Training used 70,940 of 101,343 chronological playlists. Missing identities break song sequences.",
    )
    line(
        LEFT,
        187,
        "The warm catalog contains 85,051 songs. Another 913,402 have metadata only.",
    )
    line(LEFT, 211, "Hits at 100 out of 900", 10, BOLD, GREEN)
    line(
        LEFT,
        230,
        "MostPop   63      /      OpenSearch BM25 A   64      /      HNSW   112      /      Directed graph   41",
        10,
        BOLD,
    )
    line(
        LEFT,
        248,
        "Three-way rank fusion   107      /      Frozen hybrid   158      /      Wider boosted union   190",
        10,
        BOLD,
    )
    line(
        LEFT,
        268,
        "The wider union changed retrieval. Only the 107 hits in the three-way pools were available to Stage 2.",
        9.8,
        ROMAN,
        MUTED,
    )
    section(307, "2    Rank the same 90,000 candidate entries")
    with (RESULTS / "sprint6_v1/ranking.csv").open() as f:
        ranks = {r["policy"]: r for r in csv.DictReader(f)}
    rows = [("Raw reciprocal rank fusion", "31", "0.00344", "0.02091")]
    for k, name in [
        ("cornac_bpr", "Cornac BPR"),
        ("blend", "Normalized blend"),
        ("logistic", "Logistic stack"),
        ("mmr", "Blend with artist MMR"),
    ]:
        r = ranks[k]
        rows.append(
            (
                name,
                str(round(float(r["hits10"]))),
                f"{float(r['precision10']):.5f}",
                f"{float(r['ndcg10']):.5f}",
            )
        )
    table(
        334,
        ("Method", "Hits at 10", "Precision at 10", "NDCG at 10"),
        [LEFT, 310, 438, RIGHT],
        rows,
    )
    line(
        LEFT,
        479,
        "Logistic precision gained 0.00100 [0.00011, 0.00200]. Its NDCG interval included zero. Exact five was zero.",
        9.7,
    )
    section(515, "3    Diversify and explain the five alternatives")
    line(
        LEFT,
        536,
        "Artist diversity rose from 0.464 to 0.640 with MMR. Artist exposure Gini stayed at 0.9872. The app",
    )
    line(
        LEFT,
        551,
        "shows real channel ranks and observed transitions. A zero means that the training graph lacks that link.",
    )
    note(
        574,
        "The classroom services passed parity checks and missed the search latency goal",
        [
            "OpenSearch 2.19.0 held 85,051 documents. Approximate and exact top-100 neighbors overlapped 99.90%.",
            "Neptune held 175,722 vertices and 2,868,316 edges. All 900 directed weighted lists matched the snapshot.",
            "Live search plus local graph took 531.06 ms at p95. A joint private host remains unmeasured.",
        ],
    )
    section(685, "Separate later-period result for frozen warm-v1")
    line(
        LEFT,
        706,
        "On the protected panel, 199 of 2,000 positions were recovered at 100. NDCG at ten was 0.01318.",
    )
    line(
        LEFT,
        722,
        "Exact five was 0 of 1,000. Four of six measured relative targets passed. No challenger ran on this panel.",
    )
    line(
        LEFT,
        763,
        "Sources    EXP-77 to 83   /   sprint6_v1   /   Warm-v1 model card   /   Technical report, sections 4, 7 and 8",
        9,
        ROMAN,
        MUTED,
    )
    c.showPage()
    c.save()
    return out.getvalue()


if __name__ == "__main__":
    pdf = build()
    if OUT.exists():
        if OUT.read_bytes() != pdf:
            raise ValueError("Review the changed brief before creating a new version")
    else:
        with OUT.open("xb") as f:
            f.write(pdf)
    print(OUT)
