from types import SimpleNamespace

import pytest

from deployment.sprint import serve


def test_reuse_ttl_order_exclusion_and_partial(monkeypatch):
    demo = serve.Demo.__new__(serve.Demo)
    demo.s = SimpleNamespace(c=SimpleNamespace(songs=["a", "b"]))
    demo.documents = ["a", "b"]
    demo.index = {"a": 0, "b": 1, "x": 2, "y": 3}
    demo.last_search = None
    ids = ["x", "y"]
    calls = []

    def search(body):
        calls.append(body)
        return list(ids), {}

    demo.clients = [SimpleNamespace(index="fixture", search=search)] * 2
    clock = [0]
    monkeypatch.setattr(serve, "perf_counter", lambda: clock[0])
    monkeypatch.setattr(serve, "DEPTH", 2)
    monkeypatch.setattr(serve, "lexical", lambda *a: "A")
    monkeypatch.setattr(serve, "vector", lambda *a: "ANN")
    monkeypatch.setattr(serve, "queries", lambda *a: [1, 2])

    def get(a=0, d=1):
        return demo.remote(a, d, reuse=True, parallel=False)[1]

    assert get() and not get() and len(calls) == 4
    assert get(1, 0) and len(calls) == 8
    clock[0] = 30
    assert get(1, 0) and len(calls) == 12
    ids.pop()
    assert get() and get() and demo.last_search is None
    ids.append("a")
    with pytest.raises(ValueError):
        get()
    assert demo.last_search is None
    ids[:] = ["unknown"]
    with pytest.raises(KeyError):
        get()
    assert demo.last_search is None
