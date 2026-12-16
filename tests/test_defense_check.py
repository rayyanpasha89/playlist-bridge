"""A rehearsal must fail safely if artifacts or demo processes are absent."""

import sys
from types import SimpleNamespace

import pytest

from deployment.sprint import defense_check as check


def test_aggregate_check_does_not_create_missing_reports(tmp_path):
    check.check_public()
    absent = tmp_path / "absent.json"
    with pytest.raises(FileNotFoundError):
        check.check_receipt(absent, lambda: pytest.fail("Should not run"))
    assert not absent.exists()
    absent.write_text("{}")
    with pytest.raises(ValueError, match="Aggregate drift"):
        check.check_receipt(absent, lambda: {"changed": True})
    assert absent.read_text() == "{}"


def test_brief_drift_is_rejected_without_repair(tmp_path, monkeypatch):
    brief = tmp_path / "brief.pdf"
    changed = check.BRIEF.read_bytes()[:-1]
    brief.write_bytes(changed)
    monkeypatch.setattr(check, "BRIEF", brief)
    with pytest.raises(ValueError, match="Defense brief changed"):
        check.check_public()
    assert brief.read_bytes() == changed


def test_loopback_only_and_no_redirects(monkeypatch):
    calls = []

    class Client:
        def __init__(self, host, port, timeout):
            assert (host, port, timeout) == ("127.0.0.1", 8502, 3)

        def request(self, method, path):
            calls.append((method, path))

        def getresponse(self):
            return SimpleNamespace(status=302, read=lambda _: b"ok")

        def close(self):
            calls.append("closed")

    monkeypatch.setattr(check, "HTTPConnection", Client)
    with pytest.raises(ValueError, match="Unknown demo"):
        check.healthy(443)
    with pytest.raises(ValueError, match="Health"):
        check.healthy(8502)
    assert calls == [("GET", "/_stcore/health"), "closed"]


def test_rehearsal_redacts_errors_and_runs_independent_checks(monkeypatch, capsys):
    def missing():
        raise FileNotFoundError("sensitive fixture")

    def fake(servers):
        assert not servers
        yield "Receipt", missing
        yield "Next", lambda: None

    monkeypatch.setattr(sys, "argv", ["check"])
    monkeypatch.setattr(check, "checks", fake)
    assert check.main() == 1
    out = capsys.readouterr().out
    assert "FileNotFoundError" in out and "sensitive" not in out and "OK    Next" in out


def test_classroom_reduction_rejects_drift_and_never_regenerates(tmp_path, monkeypatch):
    from deployment.sprint import evidence

    counts = {"warm": {"count": 85051}, "graph": {"matched": 900}}
    tables = {
        "retrieval.csv": "route,hits\nann,112\n",
        "ranking.csv": "policy,hits\nblend,41\n",
    }
    monkeypatch.setattr(evidence, "assemble", lambda: (counts, tables))
    folder = tmp_path / "proof"
    evidence.report(folder)
    receipt = folder / "evidence.json"
    saved = receipt.read_text()
    evidence.check_archive(folder)
    assert receipt.read_text() == saved
    with pytest.raises(FileExistsError):
        evidence.report(folder)
    receipt.write_text(saved.replace("85051", "85050"))
    with pytest.raises(ValueError, match="evidence drift"):
        evidence.check_archive(folder)
    receipt.write_text(saved)
    (folder / "ranking.csv").write_text("policy,hits\nblend,42\n")
    with pytest.raises(ValueError, match="table drift"):
        evidence.check_archive(folder)
    (folder / "ranking.csv").unlink()
    with pytest.raises(FileNotFoundError):
        evidence.check_archive(folder)
    assert not (folder / "ranking.csv").exists()


def test_cpu_install_uses_pinned_receipt_and_never_installs(monkeypatch, tmp_path):
    def unexpected(*args):
        pytest.fail("Should not install packages during preflight")

    monkeypatch.setattr(check.install_check, "measure", unexpected)
    check.check_install()
    altered = tmp_path / "receipt.json"
    altered.write_text(check.install_check.REPORT.read_text() + "\n")
    monkeypatch.setattr(check.install_check, "REPORT", altered)
    with pytest.raises(ValueError, match="receipt changed"):
        check.check_install()


def test_discovery_figure_drift_is_rejected(tmp_path):
    chart = check.defense.QUALITY / "discovery.html"
    copy = tmp_path / "discovery.html"
    copy.write_text(
        chart.read_text().replace('"ordered_artists":1', '"ordered_artists":2')
    )
    with pytest.raises(ValueError, match="Discovery figures changed"):
        check.check_discovery_view(copy)
