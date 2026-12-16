"""Challenger deployment cannot silently fall back to the archive."""

import json
import os

import pytest

from data_pipeline.aotm import file_hash
from deployment.quality import demo, portability, storage


def test_day11_anchor():
    data = json.loads(portability.REPORT.read_text())
    audit = json.loads(storage.AUDIT.read_text())
    assert (
        data["assets"]["membership.private"]
        == audit["data"]["history"]["membership_sha256"]
    )
    assert data["matches"] == 129
    assert data["storage"] == file_hash(storage.__file__)
    assert data["service"] == file_hash(demo.__file__)
    assert data["source"] == file_hash(portability.__file__)


@pytest.mark.skipif(
    os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Needs local private CPU data"
)
def test_bundled_read_only_and_corruption(tmp_path, monkeypatch):
    from deployment.sprint import host

    def forbidden(*args, **kwargs):
        pytest.fail("Raw data used for serving")

    monkeypatch.setattr(demo, "ARCHIVE", tmp_path / "absent")
    monkeypatch.setattr(demo, "playlists", forbidden)
    app = host.application()
    engine = demo.Challenger(app, bundled=True)
    assert len(engine.recommend(14, 17, True)["bridges"]) == 5
    assert engine.union.play.nnz == 621027
    buf = bytearray(storage.PATH.read_bytes())
    buf[-4] ^= 1
    path = tmp_path / "bad.private"
    path.write_bytes(buf)
    monkeypatch.setattr(storage, "PATH", path)
    with pytest.raises(ValueError, match="integrity"):
        storage.load()
    path.write_bytes(b"short")
    with pytest.raises(ValueError, match="file"):
        storage.load()
