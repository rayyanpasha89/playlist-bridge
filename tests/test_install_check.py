"""No installations, model loads, live requests or private inputs."""

import json
import sys

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from deployment.sprint import install_check as install
from deployment.sprint import install_probe as probe


def test_wheel_lock_and_environment_are_closed(tmp_path, monkeypatch):
    pins = install.pins(install.LOCK.read_text())
    assert (
        len(pins) == 55 and pins["streamlit"] == "1.68.0" and pins["torch"] == "2.15.0"
    )
    for bad in [
        "",
        "package==1",
        "--index-url https://invalid.example",
        "tool @ file:///tmp/x",
        install.LOCK.read_text() * 2,
    ]:
        with pytest.raises(ValueError):
            install.pins(bad)
    for name in (
        "PB_DEMO_LIVE",
        "PB_STUDY",
        "PB_QUALITY_BUNDLE",
        "PYTHONPATH",
        "PIP_INDEX_URL",
    ):
        monkeypatch.setenv(name, "do-not-inherit")
    env = install.fresh_env(tmp_path / "home")
    assert "do-not-inherit" not in env.values()
    assert env["PB_BUNDLE_ONLY"] == "yes"


def test_refuse_extra_inputs_and_symlink_escape(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError, match="Unexpected private inputs"):
        install.copy_runtime(tmp_path / "dest", {"sha256": {"data/raw/extra": "bad"}})
    inventory = {
        str(install.host.DEFAULT_BUNDLE / p): "x"
        for p in (*install.host.FILES, "manifest.json")
    }
    inventory.update(
        {
            str(install.host.SPRINT / p): "x"
            for p in ("bpr/items.npy", "bpr/meta.json", "logistic/model.json")
        }
    )
    first = install.host.DEFAULT_BUNDLE / "catalog.csv"
    first.parent.mkdir(parents=True)
    private = tmp_path / "unrelated"
    private.write_text("never copy")
    first.symlink_to(private)
    with pytest.raises(ValueError, match="Invalid runtime source"):
        install.copy_runtime(tmp_path / "dest", {"sha256": inventory})
    assert not (tmp_path / "dest").exists()


def test_reject_duplicated_or_changed_provenance():
    edges = csr_matrix(([2, 5], ([0, 5], [1, 9])), shape=(10, 10))
    rows = [
        {
            "path": [0, i, i + 1, 9],
            "counts": [2 if i == 1 else 0, 0, 5 if i == 4 else 0],
            "evidence": [{"rank": i}, {"rank": i + 1}],
        }
        for i in range(1, 6)
    ]
    probe.check_paths(rows, 0, 9, edges)
    with pytest.raises(ValueError, match="Duplicate"):
        probe.check_paths([rows[0]] * 5, 0, 9, edges)
    rows[3] = {**rows[3], "counts": [0, 0, 0]}
    with pytest.raises(ValueError, match="transition"):
        probe.check_paths(rows, 0, 9, edges)


def test_degree_counts_are_before_filtering_and_directional():
    edges = csr_matrix(
        (np.ones(321), (np.zeros(321, dtype=int), np.arange(1, 322))),
        shape=(2500, 2500),
    )
    rng = np.random.default_rng(42)
    row = int(rng.choice(2500, 2, replace=False)[0])
    order = np.arange(2500)
    order[0], order[row] = row, 0
    summary = probe.capacity(edges[order])
    assert summary["outgoing"]["planned_max"] == 321
    assert summary["outgoing"]["over_320"] > 0
    assert summary["incoming"]["catalog_max"] == 1


def test_preserve_results_and_reject_mismatched_receipt(tmp_path, monkeypatch):
    saved = tmp_path / "receipt.json"
    saved.write_text("{}")
    monkeypatch.setattr(install, "REPORT", saved)
    monkeypatch.setattr(sys, "argv", ["install_check", "--wheels", str(tmp_path)])
    monkeypatch.setattr(install, "measure", lambda _: pytest.fail("Reinstallation"))
    with pytest.raises(ValueError, match="Preserve"):
        install.main()
    assert json.loads(saved.read_text()) == {}
    direction = {
        "over_320": 0,
        "planned_max": 30,
        "catalog_max": 100,
        "planned_rows": 500,
    }
    fixture = {
        "sha256": install.bindings(),
        "python": "3.12.16",
        "platform": "Darwin-arm64",
        "packages": 55,
        "install_s": 1,
        "venv_bytes": 1000,
        "private_files": 14,
        "private_bytes": 183705971,
        "matched_cases": 17,
        "impressions_per_run": 16,
        "cloud": False,
        "directions": {"outgoing": direction, "incoming": direction},
    }
    install.verify(fixture)
    for key, value in (
        ("sha256", {}),
        ("private_files", 15),
        ("matched_cases", 16),
        ("cloud", True),
        ("packages", 54),
    ):
        with pytest.raises(ValueError):
            install.verify({**fixture, key: value})
    drift = {
        **fixture,
        "directions": {"incoming": {**direction, "over_320": 1}, "outgoing": direction},
    }
    with pytest.raises(ValueError, match="capacity"):
        install.verify(drift)
