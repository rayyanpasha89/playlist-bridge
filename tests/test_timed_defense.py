"""Check the 15-minute presentation against published, aggregate evidence only."""

import csv
import json
import re
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pytest

from deployment.experience.research import research

PRESENTATION = Path("output/Playlist-Bridge.pptx")
DECK = Path("output/defense/Playlist-Bridge-15-Minutes.pptx")
RESULTS = DECK.with_name("Playlist-Bridge-Stage-Results.pptx")
TALK = Path("docs/timed_defense.md")


def words(element):
    return " ".join(" ".join(element.itertext()).split())


def slide(deck, number):
    return ET.fromstring(deck.read(f"ppt/slides/slide{number}.xml"))


def test_spoken_notes_match_the_archived_talk():
    sections = TALK.read_text().split("\n## ")[1:]
    with ZipFile(DECK) as z:
        assert z.testzip() is None
        assert (
            len(sections)
            == len(
                [p for p in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+.xml", p)]
            )
            == 11
        )
        end = "0:00"
        for i, block in enumerate(sections, 1):
            index, timing, _ = block.splitlines()[0].split(" / ")
            assert int(index) == i
            start, stop = timing.split("-")
            assert start == end
            end = stop
            note = ET.fromstring(z.read(f"ppt/notesSlides/notesSlide{i}.xml"))
            paragraphs = note.findall(".//{*}txBody/{*}p")
            lines = [words(p) for p in paragraphs]
            assert lines[0] == "Notes"
            sources = lines.index("Sources")
            assert lines[sources - 2 : sources] == ["", ""]
            assert len(lines) > sources + 1
            for j, paragraph in enumerate(paragraphs):
                if j in (0, sources):
                    assert paragraph.find(".//{*}rPr").get("b") == "1"
                elif lines[j]:
                    assert paragraph.find(".//{*}buChar") is not None
            cues = dict(re.findall(r"^\*\*(.*?)\*\* (.+)$", block, re.MULTILINE))
            for key in ("Show", "Say", "Quick line"):
                assert cues[key] in words(note)
            assert timing in lines[1]
        assert end == "13:20"
        assert b"https://rayyanpasha89.github.io/playlist-bridge/" in z.read(
            "ppt/slides/_rels/slide11.xml.rels"
        )


@pytest.mark.parametrize(
    ("path", "counts"),
    [
        (PRESENTATION, {3: 2, 4: 8, 5: 4, 6: 3, 7: 2, 8: 2, 9: 6, 11: 2, 12: 4}),
        (DECK, {3: 2, 4: 8, 5: 3, 6: 2, 7: 2, 8: 6, 11: 4}),
        (RESULTS, {3: 3, 4: 8, 5: 2, 6: 3, 7: 3, 8: 6, 10: 3, 11: 4}),
    ],
)
def test_diagrams_have_attached_native_arrows(path, counts):
    with ZipFile(path) as z:
        for i, count in counts.items():
            root = slide(z, i)
            nodes = {n.get("id") for n in root.findall(".//{*}sp/{*}nvSpPr/{*}cNvPr")}
            arrows = root.findall(".//{*}cxnSp")
            assert len(arrows) == count
            for arrow in arrows:
                assert arrow.find(".//{*}stCxn").get("id") in nodes
                assert arrow.find(".//{*}endCxn").get("id") in nodes
                assert arrow.find(".//{*}tailEnd").get("type") == "triangle"


def check_charts(z, expected):
    path = "ppt/slides/charts/"
    assert len([n for n in z.namelist() if n.startswith(path + "chart")]) == len(
        expected
    )
    for i, row in enumerate(expected, 1):
        chart = ET.fromstring(z.read(path + f"chart{i}.xml"))
        cache = chart.findall(".//{*}val/{*}numRef/{*}numCache/{*}pt/{*}v")
        assert [int(v.text) for v in cache] == row
        rels = ET.fromstring(z.read(path + f"_rels/chart{i}.xml.rels"))
        book = next(e.get("Target") for e in rels if e.get("Type").endswith("/package"))
        with ZipFile(BytesIO(z.read(book.lstrip("/")))) as xlsx:
            sheet = ET.fromstring(xlsx.read("xl/worksheets/sheet1.xml"))
            values = {e.get("r"): words(e) for e in sheet.findall(".//{*}c")}
            assert values["A1"] == "Method" and values["A10"] == "Source"
            assert [int(values[f"B{j}"]) for j in range(2, 2 + len(row))] == row
            for report in re.findall(
                r"experiments/results/[\w./-]+\.(?:csv|md|json)", values["B10"]
            ):
                assert Path(report).is_file()


def test_integrated_notes_and_separate_clocks():
    with ZipFile(PRESENTATION) as z:
        assert z.testzip() is None
        presentation = ET.fromstring(z.read("ppt/presentation.xml"))
        assert len(presentation.find("{*}sldIdLst")) == 16
        page = presentation.find("{*}notesSz")
        cues = {}
        for i in range(1, 17):
            note = ET.fromstring(z.read(f"ppt/notesSlides/notesSlide{i}.xml"))
            body = next(
                s
                for s in note.findall(".//{*}sp")
                if s.find(".//{*}ph").get("type") == "body"
            )
            # A notes page can have all its text intact but outside the printed area.
            frame = body.find("{*}spPr/{*}xfrm")
            for axis in ("x", "y"):
                offset = int(frame.find("{*}off").get(axis))
                size = int(frame.find("{*}ext").get("c" + axis))
                assert offset >= 0 and 0 < size <= int(page.get("c" + axis)) - offset
            paragraphs = body.findall("{*}txBody/{*}p")
            lines = [words(p) for p in paragraphs]
            sources = lines.index("Sources")
            assert lines[0] == "Notes" and lines[sources - 2 : sources] == ["", ""]
            assert sources >= 6 and lines[sources + 1]
            for j, paragraph in enumerate(paragraphs):
                if j in (0, sources):
                    assert paragraph.find(".//{*}rPr").get("b") == "1"
                elif lines[j]:
                    assert paragraph.find(".//{*}buChar") is not None
            cues[i] = lines[1 : sources - 2]

        for block, indices, finish in (
            ("TALK", range(1, 13), "13:35"),
            ("DEMO", range(13, 16), "9:20"),
        ):
            end = "0:00"
            for i in indices:
                name, timing, _ = cues[i][0].split(maxsplit=2)
                start, stop = timing.split("–")
                assert name == block and start == end
                assert tuple(map(int, start.split(":"))) < tuple(
                    map(int, stop.split(":"))
                )
                end = stop
            assert end == finish
        assert cues[16][0].startswith("QUESTIONS 10 minutes")
        for i, step in ((13, "Make a bridge"), (14, "Rejected song"), (15, "Library")):
            assert step in " ".join(cues[i])
            assert slide(z, i).find(".//{*}pic") is not None
        assert b"http://127.0.0.1:8508/" in z.read("ppt/slides/_rels/slide13.xml.rels")
        assert b"https://rayyanpasha89.github.io/playlist-bridge/" in z.read(
            "ppt/slides/_rels/slide16.xml.rels"
        )


def test_integrated_results_and_provenance():
    data = research()
    room = data["classroom"]
    funnel, ranking = room["funnel"], room["ranking"]
    v2 = data["internal"]
    later = data["later"]["metrics"]["100"]
    reports = Path("experiments/results")
    timing = json.loads((reports / "experience_v1/browser.json").read_text())
    aws = json.loads((reports / "sprint6_v1/evidence.json").read_text())
    vectors = aws["search"]["warm"]["cloud_search"]["vector_flags"]
    matched = aws["neptune"]["development"]["matched"]
    with ZipFile(PRESENTATION) as z:
        check_charts(
            z,
            [
                [funnel["raw10"], ranking["blend"]["hits10"]],
                [
                    round(2 * later[k]["queries"] * later[k]["recall"])
                    for k in ("opener", "release")
                ],
            ],
        )
        text = {i: words(slide(z, i)) for i in range(1, 17)}
        assert f"{funnel['ann100']} of {room['slots']}" in text[6]
        assert f"cut that to {funnel['kept100']}" in text[6]
        before, after = (ranking[k]["display"]["by_5"] for k in ("blend", "mmr"))
        assert f"from {before} to {after} out of {room['queries']}" in text[8]
        gain = v2["multimodal"]["known_hits"] - v2["context"]["known_hits"]
        assert f"{gain} more songs" in text[9]
        assert f"{v2['context']['exact_count']} exact pairs disappeared" in text[9]
        assert v2["multimodal"]["exact_count"] == 0
        release = later["release"]
        assert f"{release['recall']:.2%} Recall@100" in text[10]
        assert (
            f"{round(release['joint'] * release['queries'])} of {release['queries']:,.0f}"
            in text[10]
        )
        assert "different ranking method" in text[10] and release["exact5"] == 0
        table = words(slide(z, 11).find(".//{*}tbl"))
        assert (
            f"{timing['browser_ms'][1]} ms at p95 across {timing['n']} builds" in table
        )
        assert f"{vectors:,} song vectors" in table
        assert f"{matched} saved neighbour lists" in table
        assert "assumptions" in text[12]
        assert "0 observed links" in text[15]


def test_simplified_talk_uses_the_same_evidence():
    data = research()
    room = data["classroom"]
    funnel = room["funnel"]
    ranking = room["ranking"]
    later = data["later"]["metrics"]["100"]
    with ZipFile(DECK) as z:
        check_charts(
            z,
            [
                [funnel["raw10"], ranking["blend"]["hits10"]],
                [
                    round(2 * later[k]["queries"] * later[k]["recall"])
                    for k in ("opener", "release")
                ],
            ],
        )
        sources = ET.fromstring(z.read("ppt/slides/_rels/slide3.xml.rels"))
        assert {
            e.get("Target") for e in sources if e.get("TargetMode") == "External"
        } == {
            "https://brianmcfee.net/data/aotm2011.html",
            "http://millionsongdataset.com/",
            "http://millionsongdataset.com/lastfm/",
        }
        report = Path(
            "experiments/results/masked_bridge_full_q450_e10_s86_mps_b512/REPORT.md"
        )
        windows = re.search(r"training_windows \| (\d+)", report.read_text()).group(1)
        assert f"{int(windows):,} unique training examples" in words(slide(z, 3))
        assert (
            f"from {funnel['ann100']} to {funnel['kept100']} out of {room['slots']}"
            in words(slide(z, 5))
        )
        before, after = (ranking[k]["display"]["by_5"] for k in ("blend", "mmr"))
        assert f"from {before} to {after} out of {room['queries']}" in words(
            slide(z, 7)
        )
        assert f"{later['release']['recall']:.2%} Recall@100" in words(slide(z, 9))
        assert later["release"]["exact5"] == 0


def test_stage_results_and_embedded_spreadsheets():
    data = research()
    classroom = data["classroom"]
    validation = data["validation"]["all"]
    recall = validation["metrics"]["recall"]
    expected = [
        [
            classroom["retrieval"][key]["cutoffs"]["100"]["hits"]
            for key in ("frozen_k100", "ann", "A+ann+graph", "A", "graph")
        ],
        [
            round(2 * validation["playlists"] * recall[k])
            for k in ("reference", "boost")
        ],
    ]
    with ZipFile(RESULTS) as z:
        assert z.testzip() is None
        assert "Stage results" in words(slide(z, 1))
        assert (
            len(
                [
                    n
                    for n in z.namelist()
                    if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)
                ]
            )
            == 11
        )
        check_charts(z, expected)
        text = {n: words(slide(z, n)) for n in range(2, 12)}
        reports = Path("experiments/results")
        with (reports / "charter_eval_v1_mps/destination_contrasts.csv").open() as f:
            contrast = next(
                r
                for r in csv.DictReader(f)
                if r["budget"] == "100"
                and r["metric"] == "recall"
                and r["method"] == "mlp_aa_tags"
            )
            for key in ("correct", "substituted"):
                assert f"{float(contrast[key]):.2%}" in text[2]
        with (reports / "data_utilization_v1_mps/sequence_audit.csv").open() as f:
            audit = next(r for r in csv.DictReader(f) if r["scope"] == "full_training")
            for name in ("raw", "raw_matched", "raw_strict", "raw_tagged"):
                assert f"{int(audit[name + '_positions']):,}" in text[3]
        funnel = classroom["funnel"]
        assert f"{funnel['kept100'] / classroom['slots']:.2%}" in text[5]
        assert f"added {funnel['gained_ann']} and lost {funnel['lost_ann']}" in text[5]
        assert f"from {funnel['raw10']} to" in text[6]
        for key in ("stage1", "logistic", "blend"):
            r = classroom["ranking"][key]
            assert f"{r['hits10']} {r['precision10']:.5f} {r['ndcg10']:.6f}" in text[6]
        for key in ("blend", "mmr"):
            r = classroom["ranking"][key]
            for field, decimals in (
                ("artist_ild5", 3),
                ("artist_gini10", 4),
                ("ndcg10", 5),
            ):
                assert f"{r[field]:.{decimals}f}" in text[7]
            for metric in ("by_5", "exact"):
                assert f"{r['display'][metric]} / {classroom['queries']}" in text[7]
        for key in ("context", "multimodal"):
            assert str(data["internal"][key]["known_hits"]) in text[8]
        later = data["later"]["metrics"]["100"]["release"]
        assert f"{later['recall']:.2%}" in text[9]
        assert f"{round(later['queries'] * later['joint'])} playlists" in text[9]
        assert later["exact5"] == 0


def test_printable_guides_and_cue_times():
    for name in (
        "15-Minutes",
        "Stage-Results",
        "Slide-Script",
        "Desk-Cues",
        "10-Minute-Demo",
        "10-Minute-Viva",
        "Evidence",
        "Experiments",
        "Presenter",
    ):
        with DECK.with_name(f"Playlist-Bridge-{name}.pdf").open("rb") as pdf:
            assert pdf.read(5) == b"%PDF-"
    cues = Path("docs/timed_cues.md").read_text()
    talk, demo = cues.split("## Side B")
    for number, start in re.findall(
        r"^## (\d+) / (\d+:\d+)-", TALK.read_text(), re.MULTILINE
    ):
        assert f"|{start}|{number} /" in talk
    script = Path("docs/timed_demo.md").read_text()
    times = re.findall(r"^### (\d+:\d+)-(\d+:\d+)", script, re.MULTILINE)
    assert [a for a, b in times] == re.findall(r"^\|(\d+:\d+)\|", demo, re.MULTILINE)
    assert [a for a, b in times] + ["9:20"] == ["0:00"] + [b for a, b in times]
    assert Path("docs/timed_viva.md").read_text().count("\n### ") == 12
    assert Path("docs/experiment_stories.md").read_text().count("\n### ") == 15
