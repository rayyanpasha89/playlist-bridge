"""Keep automated widget exercises out of the demo's impression history."""

import pytest


@pytest.fixture(autouse=True)
def private_demo_log(request, monkeypatch, tmp_path_factory):
    if request.node.module.__name__.split(".")[-1] in {
        "test_streamlit_app",
        "test_streamlit_real",
        "test_sprint",
    }:
        from deployment.sprint import telemetry

        monkeypatch.setattr(
            telemetry, "LOG", tmp_path_factory.mktemp("demo") / "events.jsonl"
        )
