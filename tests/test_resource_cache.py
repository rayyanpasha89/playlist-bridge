"""Archive replay only. Do not run timed requests during the suite."""

import json

import numpy as np
import pytest

from deployment.sprint import resource_cache as cache


def test_ratio_pairs_within_request_and_strict_thresholds():
    rows = np.tile([[500, 10], [25, 10]], (20, 1, 1))
    result = cache.summarize(rows)
    assert result["median_ratio"] == 20
    assert result["ci95"] == [20, 20]
    assert not result["over_20x"] and not result["below_25ms"]
    rows[0, 0, 0] = 10000
    assert cache.summarize(rows)["median_ratio"] == 20
    rows[:, 1, 0] = 24
    assert cache.summarize(rows)["over_20x"] and cache.summarize(rows)["below_25ms"]


@pytest.mark.parametrize("bad", [np.nan, -1.0, 8.0, np.inf])
def test_no_invalid_or_missing_timings(bad):
    rows = np.tile([[500.0, 10], [25, 10]], (20, 1, 1))
    with pytest.raises(ValueError):
        cache.summarize(rows[:-1])
    rows[3, 1, 0] = bad
    with pytest.raises(ValueError):
        cache.summarize(rows)


def test_private_benchmark_not_repeated(monkeypatch):
    monkeypatch.setattr(cache, "measure", lambda: pytest.fail("No new run"))
    data = json.loads(cache.REPORT.read_text())
    cache.verify(data)
    cache.main()
    data["paired_ms"][0][1][0] = 0.0
    with pytest.raises(ValueError):
        cache.verify(data)
