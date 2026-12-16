"""EXP-98 numerical and blinding invariants."""

from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from deployment.quality import coupling


def test_balance_keeps_marginals_and_invalid_cells():
    base = np.outer([1.0, 0.5, 0.3], [1.0, 0.5, 0.3])
    np.fill_diagonal(base, 0)
    base /= base.sum()
    tilted = base.copy()
    tilted[1, 0] *= 4
    q, k, err = coupling.balance(base, tilted)
    assert 0 < k <= 100 and err < 1e-8 and q[1, 0] > base[1, 0]
    assert not q.diagonal().any()
    for axis in (0, 1):
        assert np.allclose(q.sum(axis), base.sum(axis), atol=1e-8, rtol=0)
    invalid = base.copy()
    invalid[0, 0] = 1
    with pytest.raises(ValueError):
        coupling.balance(base, invalid)
    with pytest.raises(ValueError):
        coupling.balance(base, np.full_like(base, np.nan))


def test_grid_matches_training_representation():
    rng = np.random.default_rng(42)
    matrix = csr_matrix(rng.random((7, 7)))
    service = SimpleNamespace(
        n=7, tags=matrix, snapshot=SimpleNamespace(features=rng.random((7, 128)))
    )
    u = SimpleNamespace(
        s=service,
        known=np.arange(7) > 0,
        artist=np.arange(7) // 2,
        year=np.arange(7),
        pop=np.arange(7) + 1,
        t=matrix,
        edges=(matrix, matrix.T),
        tagged=np.arange(7) > 0,
    )
    ctx = SimpleNamespace(u=u, album=np.repeat("record", 7))
    b, c = np.arange(3), np.arange(3, 7)
    assert np.allclose(
        coupling.features(ctx, b, c, grid=True),
        coupling.features(ctx, np.repeat(b, 4), np.tile(c, 3)),
    )


def test_negative_sampling_has_no_original_or_missing_tracks():
    queries = [(0, 1, 2, 3), (0, 3, 4, 5), (0, 1, -1, 3), (0, 1, 6, 3)]
    rows = list(coupling.examples(queries, np.array([1, 1, 4, 1, 6, 1, 8])))
    assert rows == [(1, 2, 4, 4, 4), (3, 4, 2, 2, 2)]


def test_locked_evidence():
    import json

    from data_pipeline.aotm import file_hash

    result = json.loads(coupling.REPORT.read_text())
    assert file_hash(coupling.__file__) == result["fit"]["source"]
    assert file_hash(coupling.PROTOCOL) == result["fit"]["protocol"]
    assert result["queries"] == 1322 and result["max_margin_error"] <= 1e-8
    for name in coupling.ROUTES:
        route = result[name]
        assert route["exact5"] <= route["shortlist"] <= route["joint"] == 96
        assert route["cross_shortlist"] <= route["cross_joint"] == 34
    assert result["balanced_minus_rank"]["shortlist"]["wins"] == 1
    assert result["balanced_minus_rank"]["shortlist"]["losses"] == 2
