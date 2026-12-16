"""Run from an exclusive private Workbench directory containing the checked export."""

import json
import os
import sys
import traceback
from pathlib import Path
from time import perf_counter

import workbench as wb


def main():
    mode, action = sys.argv[1:]
    if mode not in ("synthetic", "warm") or action not in (
        "stage",
        "load",
        "verify",
        "benchmark",
    ):
        raise ValueError("Invalid operation")
    root = Path(mode)
    env = json.loads((root / "target.private").read_text())
    wb.check(
        set(env)
        == {
            "PB_RUN",
            "PB_S3_PREFIX",
            "PB_GRAPH_PREFIX",
            "PB_MANIFEST_SHA256",
            "PB_BUCKET",
            "NEPTUNE_ENDPOINT",
            "PB_LOADER_ROLE",
            "AWS_REGION",
        }
        and os.getenv("PB_IN_VPC") == "yes",
        "Private Workbench environment required",
    )
    os.environ.update(env)
    scope = wb.scope_name(env["PB_GRAPH_PREFIX"], env["PB_RUN"])
    manifest, _ = wb.approved_manifest(root)
    wb.check(manifest["mode"] == mode, "Mode")
    wb.check(
        os.getenv("PB_APPROVE") == f"{action}/{mode}/{scope}/{env['PB_S3_PREFIX']}",
        "Confirm operation and scope",
    )
    wb.check(not (root / (action + ".json")).exists(), "Action already completed")
    start = perf_counter()
    if action == "benchmark":
        from graph_probe import probe

        wb.check(os.getenv("PB_GRAPH_BENCHMARK") == scope, "Benchmark permission")
        result = probe(root)
    else:
        result = wb.execute(action, root)
    result["seconds"] = perf_counter() - start
    with (root / (action + ".json")).open("x") as f:
        json.dump(result, f)
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001 - redact service details at CLI boundary
        code = (
            getattr(e, "response", {})
            .get("Error", {})
            .get("Code", getattr(e, "code", None))
        )
        print(
            type(e).__name__,
            code,
            [
                (Path(x.filename).name, x.lineno)
                for x in traceback.extract_tb(e.__traceback__)[-6:]
            ],
        )
        if isinstance(e, ValueError) and type(e) is ValueError:
            print(str(e)[:75])
        sys.exit(1)
