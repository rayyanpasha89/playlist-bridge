"""Build the projector copy from the saved browser trace and public research results."""

import itertools
import json
import math
import os
import textwrap
from io import BytesIO
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from scripts.presenter_guide import (
    BODY,
    BOLD,
    BRICK,
    EX77,
    EX78,
    EX79,
    EX81,
    EX83,
    INK,
    MINT,
    MUTED,
    ROOT,
    RULE,
    TEAL,
    data,
)

OUT = ROOT / "output/pdf/Playlist-Bridge-Day14-Timing.pdf"
TRACE = ROOT / "experiments/results/day14_v1/browser.json"
W, H = 864, 612


def read_trace():
    trace = json.loads(TRACE.read_text())
    for key in ("warm", "cold"):
        mode = trace[key]
        rows = mode["followups"]
        if len(rows) != 30 or any(
            len(r) != 2 or not all(math.isfinite(v) and v > 0 for v in r)
            for r in [mode["first"], *rows]
        ):
            raise ValueError("Check timing observations")
        for p in (50, 90, 95, 99):
            measured = [
                sorted(col)[math.ceil(p * len(rows) / 100) - 1]
                for col in zip(*rows, strict=True)
            ]
            if measured != mode[f"p{p}"]:
                raise ValueError("Quantile disagrees with observation log")
    return trace


def build():
    trace = read_trace()
    raw = data("retrieval", "route")["A+ann+graph"]
    ranks = data("ranking", "policy")
    buf = BytesIO()
    pdf = Canvas(buf, pagesize=(W, H), invariant=1)
    pdf.setTitle("Playlist Bridge | Day 14 timing, code and classroom results")
    pdf.setAuthor("Rayyan Pasha")
    pdf.setCreator("Playlist Bridge")

    def text(x, y, s, size=15, font=BODY, color=INK, right=830):
        if pdf.stringWidth(s, font, size) > right - x:
            raise ValueError((x, y, s))
        pdf.setFillColor(HexColor(color))
        pdf.setFont(font, size)
        pdf.drawString(x, H - y, s)

    def rect(x, y, w, h, color):
        pdf.setFillColor(HexColor(color))
        pdf.rect(x, H - y - h, w, h, stroke=0, fill=1)

    def top(i, section, title, sub):
        pdf.bookmarkPage(f"p{i}")
        pdf.addOutlineEntry(title, f"p{i}")
        rect(0, 0, W, 6, TEAL)
        text(
            36,
            35,
            "PLAYLIST BRIDGE    /    RAYYAN PASHA    /    SPRINT 6",
            12,
            BOLD,
            TEAL,
        )
        text(632, 35, "17 DEC 2026      /      " + section, 12, BOLD, MUTED)
        rect(36, 49, 792, 1, RULE)
        text(36, 91, title, 33, "Times-Bold")
        text(36, 119, sub, 16, BODY, MUTED)

    def bottom(n, source, links=()):
        rect(36, 562, 792, 1, RULE)
        text(36, 587, source, 12, BODY, MUTED, 551)
        for i, (name, url) in enumerate(links):
            x = 555 + i * 57
            text(x, 587, name, 11, BOLD, TEAL)
            pdf.linkURL(url, (x, 19, x + 53, 42), thickness=0)
        text(791, 587, f"{n} / 3", 13, BOLD)
        pdf.showPage()

    def table(y, heads, rows, cols, emphasis):
        for j, row in enumerate([heads] + rows):
            start = y + 37 * j
            rect(
                36,
                start,
                792,
                37,
                INK if not j else MINT if j in emphasis else "#F3F6F8",
            )
            for k, (x, s) in enumerate(zip(cols, row, strict=True)):
                text(
                    x,
                    start + 24,
                    s,
                    13 if not j else 16,
                    BOLD if not k or not j or j in emphasis else BODY,
                    "#FFFFFF" if not j else TEAL if j in emphasis else INK,
                    cols[k + 1] - 4 if k + 1 < len(cols) else 825,
                )

    top(
        1,
        "TIMING",
        "How long until five bridges appear?",
        "Both local examples met the Day 14 browser target of under 300 ms at the 95th percentile.",
    )
    rows = []
    for label, key in [("Known songs", "warm"), ("Cold start", "cold")]:
        m = trace[key]
        rows.append(
            [label]
            + [f"{m[f][0]:.1f} ms" for f in ("first", "p50", "p95")]
            + [f"{m['p95'][1]:.1f} ms"]
        )
    table(
        142,
        ["Example", "First click", "Browser median", "Browser P95", "API P95"],
        rows,
        [49, 223, 365, 537, 702],
        {1, 2},
    )
    text(36, 287, "Browser time for each of the next 30 clicks", 17, BOLD)
    for x, label, col in [(582, "Known songs", TEAL), (723, "Cold start", "#335D9A")]:
        rect(x, 276, 13, 4, col)
        text(x + 20, 283, label, 13, BOLD, col)
    for v in [0, 20, 40, 60, 80]:
        y = 435 - 1.55 * v
        text(38, y + 4, str(v) + " ms", 12, BODY, MUTED)
        rect(98, y, 719, 0.8, RULE)
    for k, col in [("warm", TEAL), ("cold", "#335D9A")]:
        points = [
            (99 + i * 24.7, H - 435 + 1.55 * r[0])
            for i, r in enumerate(trace[k]["followups"])
        ]
        pdf.setStrokeColor(HexColor(col))
        pdf.setFillColor(HexColor(col))
        pdf.setLineWidth(1.7)
        for a, b in itertools.pairwise(points):
            pdf.line(*a, *b)
        for x, y in points:
            pdf.circle(x, y, 2.6, fill=1, stroke=0)
    for i in [1, 5, 10, 15, 20, 25, 30]:
        text(94 + (i - 1) * 24.7, 451, str(i), 12, BODY, MUTED)
    text(
        36,
        482,
        "One Mac, one session and two repeated examples. The CPU model was loaded before the first click.",
        15,
    )
    text(
        36,
        504,
        "Each click ends at a new result marker plus one animation frame. The API time excludes rendering.",
        15,
    )
    text(
        36,
        538,
        "Separate trial   /   Live OpenSearch with a local graph took 531.06 ms at P95. The goal was 150 ms.",
        15,
        BOLD,
        BRICK,
    )
    bottom(
        1,
        "Source   /   experiments/results/day14_v1/browser.json   ·   nearest-rank P95",
        [("EXP-83", EX83)],
    )

    top(
        2,
        "CODE",
        "Where the recommendation happens",
        "The interface sends one request. The local CPU service returns songs, scores, explanations and timings.",
    )

    def excerpt(x, y, w, name, a, b, expected):
        lines = (ROOT / name).read_text().splitlines()[a - 1 : b]
        if len(lines) != b - a + 1 or expected not in "\n".join(lines):
            raise ValueError("Recheck code excerpt")
        text(x, y, f"{name}    /    {a}-{b}", 13, BOLD, TEAL)
        rect(x, y + 10, w, 20 + len(lines) * 17, "#F0F5F6")
        for i, line in enumerate(textwrap.dedent("\n".join(lines)).splitlines()):
            text(x + 10, y + 34 + i * 17, line, 12.5, "Courier", INK, x + w - 4)

    text(36, 158, "1    Send the two inputs", 18, BOLD)
    excerpt(36, 182, 375, "app/day14.py", 60, 68, '"bridges"')
    text(36, 388, "2    Load the model once at startup", 18, BOLD)
    excerpt(36, 412, 375, "deployment/day14/engine.py", 80, 82, "application()")
    text(435, 158, "3    Limit how long the app waits", 18, BOLD)
    excerpt(435, 182, 393, "deployment/day14/api.py", 37, 40, "TimeoutError")
    text(435, 315, "4    Display a reason beside each song", 18, BOLD)
    excerpt(435, 339, 393, "app/day14.py", 98, 100, 'track["reason"]')
    text(
        36,
        520,
        "Known songs use neural and graph retrieval. New listeners supply tags. Each result identifies its route.",
        15,
    )
    text(
        36,
        542,
        "If the ranker is busy or takes over 250 ms, the service labels its cached popularity fallback.",
        15,
        BODY,
        MUTED,
    )
    bottom(
        2,
        "Local source excerpts   /   Versioned JSON contract in deployment/day14/contract.py",
    )

    top(
        3,
        "RESULTS",
        "What survived the ranking step?",
        "Saved classroom evaluation on 450 validation playlists. Two hidden songs per playlist give 900 targets.",
    )
    policies = [
        ("Raw fusion", raw),
        ("After pairing", ranks["stage1"]),
        ("Five-score blend", ranks["blend"]),
        ("Blend + artist MMR", ranks["mmr"]),
    ]
    rows = []
    for label, row in policies:
        diversity = (
            f"{float(row['artist_ild5']):.3f}" if "artist_ild5" in row else "No pairs"
        )
        rows.append(
            [
                label,
                row["hits10"],
                f"{float(row['precision10']):.6f}",
                f"{float(row['ndcg10']):.6f}",
                diversity,
            ]
        )
    table(
        142,
        ["Method", "Hits at 10", "Precision@10", "NDCG@10", "Artist diversity"],
        rows,
        [49, 257, 380, 536, 681],
        {3},
    )
    text(36, 358, "Stage 1   /   How many hidden songs made the top 100?", 18, BOLD)
    text(
        36,
        383,
        "BM25 found 64, vectors 112 and graph links 41. Combining them recovered 107 of 900 (11.89%).",
        15,
    )
    text(
        36,
        406,
        "The frozen local reference recovered 158 (17.56%). All rankers above used the same fusion lists.",
        15,
    )
    text(
        36,
        438,
        "Stages 2 and 3   /   Ten more top-ten hits, one more visible match",
        18,
        BOLD,
    )
    text(
        36,
        462,
        "The blend’s NDCG change had a 95% interval from -0.00227 to +0.00994. It includes zero.",
        15,
    )
    text(
        36,
        485,
        "Visible matches rose from 17 to 18 playlists out of 450. No exact pair appeared in the five alternatives.",
        15,
    )
    text(
        36,
        521,
        "Saved AWS checks    /    85,051 OpenSearch documents    /    175,722 Neptune vertices",
        15,
        BOLD,
        TEAL,
    )
    text(
        36,
        543,
        "2,868,316 directed edges    /    900 of 900 ordered, weighted neighbour checks matched locally.",
        15,
        BOLD,
        TEAL,
    )
    bottom(
        3,
        "Source   /   experiments/results/sprint6_v1   ·   original development sample",
        [("EXP-77", EX77), ("EXP-78", EX78), ("EXP-79", EX79), ("EXP-81", EX81)],
    )
    pdf.save()
    return buf.getvalue()


if __name__ == "__main__":
    content = build()
    target = Path(os.environ.get("PB_TIMING_DRAFT", OUT))
    if target.exists():
        if target.read_bytes() != content:
            raise FileExistsError("Preserve the existing timing handout")
    else:
        with target.open("xb") as stream:
            stream.write(content)
