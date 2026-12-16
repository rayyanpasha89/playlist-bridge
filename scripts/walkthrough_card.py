"""Build the two-page presenter notes from the walkthrough. ReportLab 5.1.3."""

import re
from io import BytesIO
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/pdf/Playlist-Bridge-Walkthrough.pdf"
SOURCE = ROOT / "docs/professor_walkthrough.md"
INK, GREEN, GREY, RULE = "#122F42", "#006653", "#405D6B", "#CCDBDA"
BOLD, FONT = "Helvetica-Bold", "Helvetica"
W, H = A4
L, R = 37, W - 37


def build():
    content = SOURCE.read_text().replace("–", "-").replace("’", "'")
    links = dict(re.findall(r"\[([^\]]+)\]\((https?://[^)]+)\)", content))
    sections = content.split("## Five-minute script\n")[1].split("## If time")[0]
    talk = re.findall(r"### (.+?) \| (.*?) \| (.+?)\n\n“(.+?)”", sections)
    if len(talk) != 8:
        raise ValueError("Expected eight speaking cues")
    out = BytesIO()
    c = Canvas(out, pagesize=A4, invariant=1)
    c.setTitle("Playlist Bridge | Professor walkthrough")
    c.setAuthor("Rayyan Pasha")
    c.setSubject("Classroom demonstration, preparation checklist and speaking cues")
    c.setCreator("Playlist Bridge")

    def draw(x, y, text, sz=10, font=FONT, color=INK):
        width = c.stringWidth(text, font, sz)
        if x + width > R + 0.1 or y > H - 20:
            raise ValueError("Outside page margins")
        c.setFont(font, sz)
        c.setFillColor(HexColor(color))
        c.drawString(x, H - y, text)
        return x + width

    def paragraph(x, y, text, size=10.5, leading=14):
        for line in simpleSplit(text, FONT, size, R - x):
            draw(x, y, line, size)
            y += leading
        return y

    def bar(y):
        c.setStrokeColor(HexColor(RULE))
        c.setLineWidth(0.6)
        c.line(L, H - y, R, H - y)

    def link(x, y, text, key, sz=10):
        end = draw(x, y, text, sz, BOLD, GREEN)
        c.linkURL(links[key], (x, H - y - 3, end, H - y + sz), relative=0, thickness=0)
        c.setStrokeColor(HexColor(GREEN))
        c.setLineWidth(0.45)
        c.line(x, H - y - 1.7, end, H - y - 1.7)
        return end + 18

    def page(index, title, note):
        draw(L, 34, "PLAYLIST BRIDGE     /     SPRINT 6", 9, BOLD, GREEN)
        draw(R - 161, 34, "RAYYAN PASHA    /    DEC 17-18, 2026", 8.6, BOLD, GREY)
        bar(46)
        draw(L, 81, title, 25, "Times-Bold")
        draw(L, 102, note, 10, FONT, GREY)
        bar(797)
        draw(
            L,
            815,
            "Presenter copy     /     Keep account details and private records off screen.",
            9,
            FONT,
            GREY,
        )
        draw(R - 28, 815, f"{index}  /  2", 9, BOLD, GREEN)

    page(
        1,
        "Open these five tabs before sharing",
        "Allow five minutes. Underlined labels open the demo, published source or Mumbai console.",
    )
    tabs = [
        (
            "Recommendation demo",
            "Local app   /   port 8501",
            "Choose Reference. Search Radiohead and Coldplay. Keep the first results, 100 candidates and 0.25 diversity. Tick Compare with opening-track baseline. Click Generate bridges. Leave Bridge 1 visible.",
        ),
        (
            "GitHub repository",
            "Published baseline   /   d686916",
            "Show the root and SCHEMA.md. Keep the mapping and the results report in background tabs. The new challenger and the five-row audit are local work.",
        ),
        (
            "Walkthrough",
            "Saved evidence   /   port 8502",
            "Begin at Data preparation. Use the sidebar for OpenSearch, Neptune, Stage 1, Stage 2 and New experiments. This is the dependable route if the classroom is offline.",
        ),
        (
            "OpenSearch in Mumbai",
            "Optional console   /   sign in privately",
            "Under Domains select the assigned classroom domain if permitted. Show the scoped mapping and results via the review app. Domain status alone cannot prove document counts.",
        ),
        (
            "Neptune notebooks in Mumbai",
            "Private Workbench",
            "If InService, choose Open JupyterLab. Open only the assigned capstone folder and a blank cell in a graph notebook. Keep the shared file browser and account menu hidden.",
        ),
    ]
    y = 130
    for j, (name, hint, detail) in enumerate(tabs, 1):
        draw(L, y, f"0{j}", 11, BOLD, GREY)
        end = link(L + 30, y, name, name, 12)
        draw(end, y, hint, 9, FONT, GREY)
        y = paragraph(L + 30, y + 18, detail) + 12
    x = L
    for label, key in [
        ("Schema", "SCHEMA.md"),
        ("Preprocessing", "Chronological split and gaps"),
        ("Index mapping", "BM25 and HNSW mapping"),
        ("Ranking", "Ranking code"),
        ("Classroom results", "published service report"),
    ]:
        x = link(x, y, label, key)
    bar(y + 16)
    y += 40
    draw(L, y, "If the professor wants live evidence", 14, BOLD)
    draw(
        L,
        y + 18,
        "Weekdays 09:00-19:00 IST through Dec 18. Keep login screens and the terminal private.",
        10,
        FONT,
        GREY,
    )
    y = (
        paragraph(
            L,
            y + 40,
            "In Finder press Command + Shift + G. Go to ~/playlist-bridge/artifacts/interim-review. Double-click Open-Classroom-Review.command once. Keep its window open. It starts only a local helper.",
        )
        + 7
    )
    link(L, y, "Live OpenSearch   /   8504", "live search page")
    y = (
        paragraph(
            L,
            y + 17,
            "Keep the preset artists. Click Run read-only search once. Show the timestamp, count, Actual index settings and mapping, then the BM25 and HNSW results. On error use the saved view.",
        )
        + 6
    )
    link(L, y, "Live graph instructions   /   8504", "live review → Neptune")
    y = (
        paragraph(
            L,
            y + 17,
            "Copy only Bounded graph path, including %%gremlin. In the assigned Workbench cell use Shift + Enter once. Select Graph if available. The table is also valid. Never run all cells, upload files or submit a loader.",
        )
        + 5
    )
    bar(y)
    y += 20
    draw(L, y, "If either service is unavailable", 11, BOLD)
    y = paragraph(
        L,
        y + 17,
        '"I am showing the saved classroom verification. I have not confirmed current availability." Return to port 8502. Use the two-page defense brief if the local demo also fails.',
    )
    bar(y + 3)
    draw(L, y + 24, "If time runs short", 11, BOLD)
    y = paragraph(
        L,
        y + 41,
        "Show Bridge 1, the time split and the Stage 1 and Stage 2 tables. Say that 107 targets reached the ranker, top-ten hits rose from 31 to 41, and an exact historical pair still appeared zero times. Ask what the professor wants to see at the final defense.",
    )
    if y > 801:
        raise ValueError(f"Preparation overflow {y}")
    c.showPage()
    page(
        2,
        "Five minutes, from demo to decision",
        "Use the first line as a cue for where to click. Pause after each result and show it on screen.",
    )
    y = 130
    for timing, action, detail, text in talk:
        draw(L, y, timing, 10, BOLD, GREEN)
        draw(L + 78, y, action + "    /    " + detail, 10.7, BOLD, INK)
        y = paragraph(L, y + 16, text, 10.3, 12.65) + 10
    bar(y)
    draw(L, y + 18, "If asked why the scores are low", 10.7, BOLD)
    y = paragraph(
        L,
        y + 34,
        "We have one recorded answer per position. A hit at rank one earns 1 in NDCG. Rank three earns 0.5. The 41 hits give 41/900 for hit rate and 41/9,000 for precision. Only 24 of 450 candidate pools contained both answers. Five reached the pair shortlist. Other choices need listener feedback.",
        10,
        12.2,
    )
    if y > 800:
        raise ValueError(f"Script overflow {y}")
    c.showPage()
    c.save()
    return out.getvalue()


if __name__ == "__main__":
    payload = build()
    if OUT.exists():
        if OUT.read_bytes() != payload:
            raise ValueError("Existing presenter copy differs")
    else:
        with OUT.open("xb") as stream:
            stream.write(payload)
    print(OUT.name)
