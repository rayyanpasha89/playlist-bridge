"""Keep artist matches separate from recording-level recovery."""

import json
import os

import pytest

from data_pipeline.aotm import file_hash
from deployment.quality import artist_ceiling as c

ARTISTS = list("AXYDXYYXZZ") + [""] + [f"other{i}" for i in range(20)]
Q = (0, 1, 2, 3)
ROWS = [4, 5, 1, 8, 7, 9, 10, 6, 4, 8]


def test_ordered_and_recombined_are_distinct_even_with_repeats():
    result, targets, columns = c.observe(Q, ROWS, ARTISTS, True)
    assert targets == ("X", "Y")
    assert "" not in columns[0]
    assert result == {
        "exact_song": 1,
        "artist_only": 1,
        "missing_artist": 0,
        "any_artist": 1,
        "both_columns": 1,
        "ordered_artists": 1,
        "recombination_only": 0,
    }
    split = c.observe(Q, [4, 9, 1, 8, 7, 9, 10, 6, 4, 8], ARTISTS, True)[0]
    assert split["ordered_artists"] == 0 and split["recombination_only"] == 1
    reverse = c.observe(Q, [2, 1, 9, 7, 10, 4, 9, 4, 6, 8], ARTISTS, True)[0]
    assert reverse["missing_artist"] == 2 and not reverse["any_artist"]
    same = c.observe((0, 1, 4, 3), [1, 7, *ROWS[2:]], ARTISTS, True)[0]
    assert same["ordered_artists"] == 1 and same["exact_song"] == 1


def test_strict_ids_and_separate_top_tens():
    for q in ((0, 1, 10, 3), (0, 1, -1, 3), (0, 0, 2, 3), (0, 1, 31, 3)):
        with pytest.raises(ValueError):
            c.observe(q, ROWS, ARTISTS, True)
    with pytest.raises(ValueError):
        c.observe(Q, [0, *ROWS[1:]], ARTISTS, True)
    with pytest.raises(ValueError):
        c.observe(Q, [4, 5] * 10, ARTISTS, False)
    with pytest.raises(ValueError):
        c.observe(Q, [4, 5] * 5, ARTISTS, True)
    stats = c.observe(Q, [1, *range(11, 20), 2, *range(11, 20)], ARTISTS, False)[0]
    assert stats["exact_song"] == 2 and "ordered_artists" not in stats


def test_off_diagonal_matches_exhaustive_pairing_with_duplicates():
    rows = [
        c.observe(q, ROWS, ARTISTS, True)
        for q in (Q, (0, 1, 8, 3), (0, 8, 1, 3), (0, 11, 12, 3))
    ]
    expected = sum(
        t in col
        for i, (_, targets, _) in enumerate(rows)
        for j, (_, _, choices) in enumerate(rows)
        if i != j
        for t, col in zip(targets, choices, strict=True)
    ) / (len(rows) - 1)
    assert c.aggregate(rows)["other_lists_expected_positions"] == expected
    with pytest.raises(ValueError):
        c.aggregate(rows[:1])


def test_results_preserve_artist_and_position_denominators():
    saved = json.loads(c.REPORT.read_text())
    assert saved["source"] == file_hash(c.__file__)
    assert saved["protocol"] == file_hash(c.PROTOCOL)
    for sample, n in (("first", 588), ("second", 583)):
        group = saved["groups"][sample]
        diff = group["any_artist_delta"]
        assert n == group["playlists"] == diff["wins"] + diff["losses"] + diff["ties"]
        assert (
            diff["wins"] - diff["losses"]
            == group["boost"]["any_artist"] - group["reference"]["any_artist"]
        )
        for route in c.ROUTES:
            data = group[route]
            hits = data["exact_song"] + data["artist_only"]
            assert hits == data["any_artist"] + data["both_columns"]
            assert hits + data["missing_artist"] == 2 * n
            if sample == "second":
                assert (
                    data["both_columns"]
                    == data["ordered_artists"] + data["recombination_only"]
                )
            else:
                assert "ordered_artists" not in data


@pytest.mark.skipif(
    os.environ.get("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Private records"
)
def test_private_lists_reconcile():
    assert c.audit() == json.loads(c.REPORT.read_text())
