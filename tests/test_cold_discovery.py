"""The fifth bridge can introduce a new song only at a repeated position."""

import sqlite3
from contextlib import closing

import numpy as np
import pytest

from deployment.quality import cold_discovery as cold

LEFT = [2, 3, 4, 5, 6, 7, 8, 9, 2, 10]
RIGHT = [2, 3, 4, 5, 6, 7, 8, 9, 10, 3]


def test_repeated_column_and_order_are_required():
    for side, shown in enumerate([LEFT, RIGHT]):
        assert cold.replaceable(0, 1, shown) == side
        assert cold.neighbors(0, 1, shown, side) == (side, 10)
        after = cold.substitute(0, 1, shown, side, cold.WARM)
        assert after[:8] == shown[:8] and after[8 + side] == cold.WARM
        assert after[9 - side] == shown[9 - side]
        with pytest.raises(ValueError):
            cold.substitute(0, 1, shown, 1 - side, cold.WARM)
    assert cold.replaceable(0, 1, LEFT[:8] + [3, 2]) is None
    assert cold.replaceable(0, 1, LEFT[:8] + [2, 5]) == 0
    for bad in (0, cold.WARM - 1, cold.WARM + cold.SIZE):
        with pytest.raises(ValueError):
            cold.substitute(0, 1, LEFT, 0, bad)
    for last in ([2, 3], [0, 5], [6, 6], [2, -1]):
        with pytest.raises(ValueError):
            cold.replaceable(0, 1, LEFT[:8] + last)


def test_balance_filters_incomplete_metadata_and_ties():
    scores = np.array(
        [[1, 0.99, 0.98, 0.9, 0.7, 0.7, 0.5], [1, 1, 0, 0.1, 0.7, 0.7, 0.5]]
    )

    def meta(i):
        return ("existing" if i == 0 else "new", "artist", "" if i == 1 else "title")

    result = cold.select(scores, meta, {"existing"}, cold.ARMS)
    assert result["endpoint"]["item"] == cold.WARM + 3
    assert result["balanced"]["item"] == cold.WARM + 4
    assert (
        cold.select(scores, meta, {"existing"}, ("balanced",))["balanced"]
        == result["balanced"]
    )
    assert cold.select(scores, meta, {"new", "existing"}, cold.ARMS) == {}
    assert cold.select(scores * 0, meta, set(), cold.ARMS) == {}
    scores[0, 0] = np.nan
    with pytest.raises(ValueError):
        cold.select(scores, meta, set(), cold.ARMS)


def test_identity_resolution_requires_song_and_track():
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("create table songs(song_id,artist_id,artist_name,title,track_id)")
        db.execute("insert into songs values('s','a','name','title','t')")
        assert cold.lookup(db, "s", "t") == ("a", "name", "title")
        for pair in (("unknown", "t"), ("s", "unknown")):
            with pytest.raises(ValueError):
                cold.lookup(db, *pair)


def test_missing_evidence_preserves_original():
    idx = cold.Discovery.__new__(cold.Discovery)
    idx.artists = [""] * 11
    assert idx.choose(0, 1, LEFT)["reason"] == "unknown_artist"
    assert idx.choose(0, 1, LEFT[:8] + [3, 2])["reason"] == "no_repeat"
    from scipy.sparse import csr_matrix

    idx.artists = ["known"] * 11
    idx.tags = csr_matrix((11, 3))
    assert idx.choose(0, 1, LEFT)["reason"] == "missing_tags"
