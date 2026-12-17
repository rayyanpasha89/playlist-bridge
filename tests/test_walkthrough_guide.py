"""Exercise the presenter PDF in memory, without classroom settings or requests."""

from io import BytesIO
from shutil import copyfile
from urllib.parse import urlsplit

import pytest


@pytest.fixture(scope="module")
def guide(tmp_path_factory):
    pytest.importorskip("reportlab")
    reader = pytest.importorskip("pypdf").PdfReader
    from scripts import walkthrough_live as live

    # Only the aggregate timing trace is needed on a clean checkout.
    root = tmp_path_factory.mktemp("presenter")
    trace = "experiments/results/day14_v1/browser.json"
    (root / trace).parent.mkdir(parents=True)
    copyfile(live.ROOT / trace, root / trace)
    with pytest.MonkeyPatch.context() as settings:
        settings.setattr(live, "ROOT", root)
        settings.delenv("PB_DEMO_NOTEBOOK", raising=False)
        settings.delenv("PB_DEMO_FOLDER", raising=False)
        pdf = reader(BytesIO(live.build()))
    return live, pdf


def test_guide_round_trips_and_link_scopes(guide):
    live, pdf = guide
    pages = {page.indirect_reference.idnum: i for i, page in enumerate(pdf.pages, 1)}
    assert len(pages) == len(pdf.outline) == live.Cards.total
    links = {}
    for i, page in enumerate(pdf.pages, 1):
        links[i] = set()
        for annot in page["/Annots"]:
            link = annot.get_object()
            if "/Dest" in link:
                links[i].add(pages[link["/Dest"][0].idnum])
            else:
                uri = link["/A"]["/URI"]
                url = urlsplit(uri)
                assert url.username is None and url.password is None
                assert (
                    uri == live.NEPTUNE
                    and i == 9
                    or uri == live.GH
                    or uri.startswith(live.GH + "/")
                    or url.hostname == "127.0.0.1"
                    and url.port in (8501, 8502, 8504, 8505, 8515)
                )
        assert live.FINDER in links[i]
        if i < len(pages):
            assert i + 1 in links[i]
    assert set(live.TOPICS) <= links[live.FINDER]
    for page, (topic, _, _) in live.PROMPTS.items():
        assert topic in links[page] and page in links[topic]
    for n, topic in live.TOPICS.items():
        assert topic.back in links[n]
        text = " ".join(pdf.pages[n - 1].extract_text().split())
        for question, answer in topic.qa:
            assert question in text and answer in text


def test_spoken_metrics_match_archived_results(guide):
    from scripts.presenter_guide import data

    _, pdf = guide
    retrieval = data("retrieval", "route")
    raw = retrieval["A+ann+graph"]
    blend = data("ranking", "policy")["blend"]
    stage_one = " ".join(pdf.pages[9].extract_text().split())
    stage_two = " ".join(pdf.pages[10].extract_text().split())
    assert f"{raw['hits100']} of 900" in stage_one
    assert f"{float(raw['recall100']) * 100:.2f} percent" in stage_one
    assert f"{retrieval['ann']['hits100']} answers" in stage_one
    for row in (raw, blend):
        assert row["hits10"] in stage_two
        assert f"{float(row['precision10']):.5f}" in stage_two
        assert f"{float(row['ndcg10']):.4f}" in stage_two
