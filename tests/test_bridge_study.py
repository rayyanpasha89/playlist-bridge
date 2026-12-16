"""Only temporary study data is written by tests."""

import hashlib
import json
import sqlite3
from collections import Counter

import pytest

from deployment.study import deck, design, results


def fixture_deck():
    task = {"arms": ["opener", "boost"], "paths": [[1, 2, 3, 4], [1, 5, 6, 4]]}
    return {
        "packs": [[task] * 10] * 20,
        "labels": {str(i): f"Song {i}" for i in range(1, 7)},
    }


def pin_fixture(source, monkeypatch):
    receipt = source.parent / "fixture-design.json"
    receipt.write_text(
        json.dumps({"deck_sha256": hashlib.sha256(source.read_bytes()).hexdigest()})
    )
    monkeypatch.setattr(design, "DESIGN", receipt)


def test_collection_integrity_and_private_export(tmp_path, monkeypatch):
    db = tmp_path / "fixture.sqlite"
    source = tmp_path / "fixture.private"
    source.write_text(json.dumps(fixture_deck()))
    pin_fixture(source, monkeypatch)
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
    assert analysis["preference_by_boost_side"] == {"A": {}, "B": {"boost": 20}}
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
    pin_fixture(source, monkeypatch)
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
    for side in ("A", "B"):
        for name in results.QUESTIONS:
            at.segmented_control(key=f"1_{side}_{name}").set_value(3)
    at.segmented_control(key="basis_1").set_value(
        "Song information or partial listening"
    )
    at.segmented_control(key="pref_1").set_value("Tie")
    at.button(key="submit_1").click().run()
    assert at.session_state["study_pos"] == 2 and not at.exception
    at.button(key="end").click().run()
    assert at.success and not at.exception
    rows, summary = results.extract(db, *deck.load(source))
    assert summary == {"consented": 1, "judgments": 1, "skipped": 1, "unanswered": 8}
    assert rows[0]["basis"] == "metadata" and rows[0]["preference"] == "Tie"
    assert list(results.analyze(rows)) == ["opener_metadata"]


@pytest.mark.skipif(not deck.DECK.exists(), reason="Optional private deck")
def test_real_deck_balance():
    assert design.audit() == json.loads(design.DESIGN.read_text())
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


def test_pre_consent_drift_and_no_write_preview(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest

    source, db = tmp_path / "fixture.private", tmp_path / "responses.sqlite"
    source.write_text(json.dumps(fixture_deck()))
    pin_fixture(source, monkeypatch)
    monkeypatch.setattr(deck, "DECK", source)
    monkeypatch.setattr(deck, "ROOT", tmp_path)
    monkeypatch.setattr(results, "DB", db)
    monkeypatch.setenv("PB_STUDY", "preview")
    monkeypatch.delenv("PB_STUDY_APPROVED", raising=False)
    at = AppTest.from_file("../app/app.py").run()
    at.checkbox(key="consent").check().run()
    at.button(key="begin").click().run()
    for i in range(10):
        assert not at.error and not at.exception and len(at.text) == 8
        at.button(key=f"skip_{i}").click().run()
    assert at.success and not db.exists()
    source.write_text(source.read_text().replace("Song 1", "Changed"))
    monkeypatch.setenv("PB_STUDY", "collect")
    monkeypatch.setenv("PB_STUDY_APPROVED", "yes")
    at = AppTest.from_file("../app/app.py").run()
    assert at.error and not at.button and not db.exists()


def test_reject_response_gap_and_database_link(tmp_path):
    db = tmp_path / "responses.sqlite"
    person = results.enroll(db, "test")
    results.save(db, person, 0, None)
    with sqlite3.connect(db) as conn:
        conn.execute("update answer set pos=2")
    conn.close()
    with pytest.raises(ValueError, match="sequence"):
        results.extract(db, fixture_deck(), "test")
    link = tmp_path / "alias"
    link.symlink_to(db)
    with pytest.raises(ValueError, match="Unexpected"):
        results.enroll(link, "test")
    with pytest.raises(ValueError):
        results.save(link, person, 1, None)
    with pytest.raises(ValueError):
        results.extract(link, fixture_deck(), "test")
