"""Public, synthetic tests for the sealed internal comparison."""

import hashlib
import json
from pathlib import Path

import numpy as np

from deployment.v2.check import RESULT, paired
from deployment.v2.features import PROTOCOL, WIDTHS, directed, membership


def test_prefix_membership_is_not_adjacency():
    history = [("1", [(0, 1, 4), (2, 3)]), ("2", [(4, 2)])]
    seen, dates = membership(history, "2", 5)
    assert dates == ["1"] and seen.sum() == 5
    assert directed(history, "2", 5, 1)[4, 2] == 0
    assert directed(history, "2", 5, 2)[0, 4] == 1
    assert directed(history, "2", 5, 2)[1, 2] == 0


def test_creator_pairing_uses_ratio():
    diff = np.array([[1.0, 0.0], [0.0, 0.0], [-1.0, 0.0]])
    np.testing.assert_allclose(paired([0, 0, 1], diff), [[-1.0, 0.5], [0.0, 0.0]])


def test_fixed_denominators_and_no_promotion():
    d = json.loads(RESULT.read_text())
    assert (
        d["training"]["protocol"]["sha256"]
        == hashlib.sha256(PROTOCOL.read_bytes()).hexdigest()
    )
    assert d["training"]["widths"] == WIDTHS
    assert d["positions"] == d["queries"] * 2 == 2644
    assert d["positions"] - d["known"] == 382
    for name in (*WIDTHS, "joint_decoder"):
        m = d[name]
        assert m["known_hits"] == round(m["recall"] * 2644)
        assert m["exact_count"] <= m["shortlist"] <= m["joint_count"]
        assert m["exact_count"] <= m["visible"] <= 1322
    assert not d["advance"] and not d["advance_decoder"]
    assert Path("deployment/v2/check.py").is_file()
