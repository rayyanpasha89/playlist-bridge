"""Check the editable presentation against the existing public aggregates, without models."""

import csv
import re
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from deployment.experience.research import research

FOLDER = Path("output/defense")
DECK = FOLDER / "Playlist-Bridge-Final.pptx"


def charts():
    archive = research()
    classroom = archive["classroom"]
    v2 = archive["internal"]
    audit = Path("experiments/results/data_utilization_v1_mps/sequence_audit.csv")
    with audit.open(newline="") as handle:
        raw = next(
            row for row in csv.DictReader(handle) if row["scope"] == "full_training"
        )
    loss = classroom["funnel"]
    shown = classroom["ranking"]["mmr"]["display"]
    return [
        [
            int(raw[k])
            for k in (
                "raw_positions",
                "raw_matched_positions",
                "raw_strict_positions",
                "raw_tagged_positions",
            )
        ],
        [
            classroom["retrieval"][k]["cutoffs"]["100"]["hits"]
            for k in ("frozen_k100", "ann", "A+ann+graph", "A", "graph")
        ],
        [
            loss["known_joint"],
            loss["union_joint"],
            loss["kept100_joint"],
            shown["shortlist"],
            shown["exact"],
        ],
        [
            v2["known"],
            *[v2["gates"][k]["hits"] for k in ("original", "directed", "union")],
            v2["multimodal"]["known_hits"],
        ],
    ]


def test_native_charts_and_embedded_cells_follow_archives():
    with ZipFile(DECK) as deck:
        for i, expected in enumerate(charts(), 1):
            root = "ppt/slides/charts/"
            chart = ET.fromstring(deck.read(root + f"chart{i}.xml"))
            values = chart.findall(".//{*}val/{*}numRef/{*}numCache/{*}pt/{*}v")
            assert [int(v.text) for v in values] == expected
            relationships = ET.fromstring(deck.read(root + f"_rels/chart{i}.xml.rels"))
            book = next(
                e.attrib["Target"]
                for e in relationships
                if e.attrib["Type"].endswith("/package")
            )
            with ZipFile(BytesIO(deck.read(book.lstrip("/")))) as embedded:
                sheet = ET.fromstring(embedded.read("xl/worksheets/sheet1.xml"))
                cells = {
                    c.attrib["r"]: c.findtext("{*}v") for c in sheet.iterfind(".//{*}c")
                }
                assert [
                    int(cells[f"B{k + 2}"]) for k in range(len(expected))
                ] == expected


def test_notes_tables_cards_and_handbook():
    with ZipFile(DECK) as z:
        assert z.testzip() is None
        pages = [
            n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)
        ]
        assert len(pages) == 24
        assert (
            sum(len(ET.fromstring(z.read(n)).findall(".//{*}tbl")) for n in pages) == 12
        )
        for i in range(1, 25):
            assert b"Sources" in z.read(f"ppt/notesSlides/notesSlide{i}.xml")
        assert b"https://rayyanpasha89.github.io/playlist-bridge/" in z.read(
            "ppt/slides/_rels/slide11.xml.rels"
        )
    cues = Path("docs/defense_cues.md").read_text()
    assert re.findall(r"^## (\d+) ", cues, re.MULTILINE) == [
        f"{i:02}" for i in range(1, 25)
    ]
    assert Path("docs/viva_handbook.md").read_text().count("\n### ") == 72
    for name in ("Final", "Cue-Cards", "Demo-Runbook", "Viva-Handbook"):
        assert (
            (FOLDER / f"Playlist-Bridge-{name}.pdf").read_bytes().startswith(b"%PDF-")
        )
