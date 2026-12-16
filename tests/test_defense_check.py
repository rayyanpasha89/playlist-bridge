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
