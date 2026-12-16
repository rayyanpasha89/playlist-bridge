"""Only temporary study data is written by tests."""

import hashlib
import json
from collections import Counter

import pytest

from deployment.study import deck, results


def fixture_deck():
    task = {"arms": ["opener", "boost"], "paths": [[1, 2, 3, 4], [1, 5, 6, 4]]}
    return {
        "packs": [[task] * 10] * 20,
        "labels": {str(i): f"Song {i}" for i in range(1, 7)},
    }


def test_collection_integrity_and_private_export(tmp_path, monkeypatch):
    db = tmp_path / "fixture.sqlite"
    source = tmp_path / "fixture.private"
    source.write_text(json.dumps(fixture_deck()))
    data, stamp = deck.load(source)
    answer = {
        "A": dict.fromkeys(results.QUESTIONS, 1),
        "B": dict.fromkeys(results.QUESTIONS, 5),
        "preference": "B",
        "listened": True,
    }
    for i in range(20):
        user = results.enroll(db, stamp)
        assert user[1] == i
        with pytest.raises(ValueError):
            results.save(db, user, 0, {**answer, "A": {"coherence": 0}})
        results.save(db, user, 0, answer)
        with pytest.raises(ValueError):
            results.save(db, user, 0, answer)
        results.save(db, user, 1, None)
    with pytest.raises(ValueError):
        results.enroll(db, stamp)
    with pytest.raises(ValueError):
        results.extract(db, data, "wrong")
    rows, summary = results.extract(db, data, stamp)
    assert summary == {
        "consented": 20,
        "skipped": 20,
        "unanswered": 160,
        "judgments": 20,
    }
    assert len({r["person"] for r in rows}) == 20
    analysis = results.analyze(rows)["opener_listened"]
    assert analysis["paired_differences"]["save"]["ci95"] == [4, 4]
    assert analysis["preference"] == {"boost": 20}
    assert (
        results.analyze(rows[:2])["opener_listened"]["paired_differences"]["save"][
            "ci95"
        ]
        is None
    )
    for k, v in (("ROOT", tmp_path), ("DECK", source), ("DB", db)):
        monkeypatch.setattr(results, k, v)
    results.export()
    csv = next(tmp_path.glob("export-*/*.csv")).read_text()
    assert len(csv.splitlines()) == 21 and "Song" not in csv and "paths" not in csv


def test_blind_audio_all_or_none(tmp_path):
    task = fixture_deck()["packs"][0][0]
    assert not deck.audio(tmp_path, task)
    blob = b"test"
    item = {
        "permitted": True,
        "sha256": hashlib.sha256(blob).hexdigest(),
        "transcript": "Test",
    }
    rights = {str(i): item for i in range(1, 7)}
    for i in rights:
        (tmp_path / f"{i}.mp3").write_bytes(blob)
    allow = tmp_path / "rights.private"
    allow.write_text(json.dumps(rights))
    assert len(deck.audio(tmp_path, task)) == 6
    allow.write_text(json.dumps({**rights, "3": {"permitted": False}}))
    assert not deck.audio(tmp_path, task)
    allow.write_text(json.dumps(rights))
    (tmp_path / "5.mp3").write_bytes(b"changed")
    with pytest.raises(ValueError):
        deck.audio(tmp_path, task)


def test_study_consent_and_blinding(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    source = tmp_path / "test.private"
    source.write_text(json.dumps(fixture_deck()))
    db = tmp_path / "study.sqlite"
    monkeypatch.setattr(deck, "ROOT", tmp_path)
    monkeypatch.setattr(deck, "DECK", source)
    monkeypatch.setattr(results, "DB", db)
    monkeypatch.setenv("PB_STUDY", "collect")
    monkeypatch.delenv("PB_STUDY_APPROVED", raising=False)
    at = AppTest.from_file("../app/app.py").run()
    assert at.error and not db.exists()
    monkeypatch.setenv("PB_STUDY_APPROVED", "yes")
    at.run()
    assert at.button(key="begin").disabled and not db.exists()
    at.checkbox(key="consent").check().run()
    at.button(key="begin").click().run()
    assert db.exists() and len(at.text) == 8 and not at.selectbox and not at.exception
    assert "opener" not in str(at.text) and "boost" not in str(at.text)
    at.button(key="submit_0").click().run()
    assert at.warning
    at.button(key="skip_0").click().run()
    assert at.session_state["study_pos"] == 1
    at.button(key="end").click().run()
    assert at.success and not at.exception
    assert results.extract(db, *deck.load(source))[1]["skipped"] == 1


@pytest.mark.skipif(not deck.DECK.exists(), reason="Optional private deck")
def test_real_deck_balance():
    data, _ = deck.load(deck.DECK)
    for pack in data["packs"]:
        assert Counter(arm for row in pack for arm in row["arms"]) == {
            "boost": 10,
            "opener": 3,
            "history": 3,
            "reference": 4,
        }
        assert sum(row["arms"][0] == "boost" for row in pack) == 5
        for row in pack:
            x, y = row["paths"]
            assert len(set(x)) == len(set(y)) == 4 and x[::3] == y[::3] and x != y
