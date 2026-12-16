"""EXP-108. Default to checking the saved report. A new installation is explicit."""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from data_pipeline.aotm import file_hash
from deployment.sprint import host
from mlops.bundle import require

LOCK = Path("requirements-cpu-macos-arm64.lock")
REPORT = host.EVIDENCE.with_name("clean_host.json")
PROBE = Path("deployment/sprint/install_probe.py")
SOURCES = (
    ".gitignore",
    "app/app.py",
    "configs/release_v1.json",
    "data_pipeline",
    "deployment/*.py",
    "evaluation",
    "experiments/*.py",
    "mlops",
    "models/*.py",
    "reranking/*.py",
    "retrieval",
    "scripts/sprint_demo.sh",
    str(host.FREEZE),
    str(host.EVIDENCE),
    str(LOCK),
)


def pins(text):
    result = {}
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(
            r"([a-z0-9-]+)==([0-9.]+) --hash=sha256:([0-9a-f]{64})", line
        )
        if not match or match[1] in result:
            raise ValueError("Expected unique hashed wheels only")
        result[match[1]] = match[2]
    require(result, "Empty dependency set")
    return result


def bindings():
    return {
        str(p): file_hash(p)
        for p in (
            LOCK,
            PROBE,
            Path("app/app.py"),
            Path("deployment/sprint/install_check.py"),
            Path("deployment/sprint/host.py"),
            Path("deployment/sprint/serve.py"),
            Path("deployment/sprint/ui.py"),
            Path("deployment/sprint/cold_ui.py"),
            Path("deployment/sprint/cold_bridge.py"),
            Path("reranking/sprint.py"),
            host.EVIDENCE,
            host.FREEZE,
        )
    }


def verify(record):
    prior = json.loads(host.EVIDENCE.with_name("cpu_serving.json").read_text())
    require(
        record["sha256"] == bindings()
        and record["python"].startswith("3.12.")
        and record["platform"] == "Darwin-arm64"
        and record["packages"] == len(pins(LOCK.read_text()))
        and record["install_s"] > 0
        and record["venv_bytes"] > 0,
        "Installation binding",
    )
    require(
        all(record[k] == prior[k] for k in ("private_files", "private_bytes"))
        and record["matched_cases"] == 17
        and record["impressions_per_run"] == 16
        and record["cloud"] is False,
        "Runtime parity",
    )
    for direction in ("incoming", "outgoing"):
        v = record["directions"][direction]
        require(
            v["over_320"] == 0
            and 0 < v["planned_max"] <= v["catalog_max"]
            and v["planned_max"] <= 320
            and v["planned_max"] <= v["planned_rows"] <= 201 * v["planned_max"],
            "Graph capacity",
        )


def fresh_env(home):
    home.mkdir(mode=0o700)
    return {
        "HOME": str(home),
        "PATH": os.defpath,
        "PIP_CONFIG_FILE": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "PB_BUNDLE_ONLY": "yes",
        "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false",
        "MPLBACKEND": "Agg",
    }


def run(args, cwd, env):
    p = subprocess.run(
        args, cwd=cwd, env=env, check=False, capture_output=True, text=True, timeout=240
    )
    if p.returncode:
        with tempfile.NamedTemporaryFile(
            dir="artifacts",
            prefix="install-failure-",
            suffix=".log",
            mode="w",
            delete=False,
        ) as log:
            log.write(p.stdout + p.stderr)
        raise RuntimeError(
            "Failed installation check. Private log: " + Path(log.name).name
        )
    return p.stdout.strip()


def copy_runtime(project, inventory):
    allowed = {host.DEFAULT_BUNDLE / f for f in (*host.FILES, "manifest.json")}
    allowed.update(
        host.SPRINT / f
        for f in ("bpr/meta.json", "bpr/items.npy", "logistic/model.json")
    )
    require(
        set(inventory["sha256"]) == {str(p) for p in allowed},
        "Unexpected private inputs",
    )
    for name, digest in inventory["sha256"].items():
        src = Path(name)
        require(
            src.resolve() == Path.cwd() / src
            and (project / src).resolve() == project.resolve() / src
            and src.is_file(),
            "Invalid runtime source",
        )
        dest = project / src
        dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with src.open("rb") as infile, dest.open("xb") as output:
            shutil.copyfileobj(infile, output)
        require(file_hash(dest) == digest, "Asset changed while copying")
    actual = {
        str(p.relative_to(project))
        for root in ("artifacts", "data")
        for p in (project / root).rglob("*")
        if p.is_file()
    }
    require(
        actual == set(inventory["sha256"]) and len(actual) == 14,
        "Unexpected private inputs",
    )


def measure(wheels):
    require(
        platform.system() == "Darwin"
        and platform.machine() == "arm64"
        and sys.version_info[:2] == (3, 12),
        "Expected Apple Silicon CPython 3.12",
    )
    require(wheels.is_dir(), "Local wheel directory required")
    expected = pins(LOCK.read_text())
    start = datetime.now(UTC).isoformat()
    with tempfile.TemporaryDirectory(prefix="playlist-cpu-") as name:
        root = Path(name)
        env = fresh_env(root / "install")
        source = Path.cwd()
        project = root / "project"
        commit = run(["git", "rev-parse", "HEAD"], source, env)
        require(
            not run(["git", "status", "--porcelain", "--", *SOURCES], source, env),
            "Commit runtime sources first",
        )
        # The normal release guard needs Git history. Never inherit a remote URL.
        run(
            [
                "git",
                "-c",
                "protocol.allow=never",
                "-c",
                "protocol.file.allow=always",
                "clone",
                "--no-local",
                "--quiet",
                "--single-branch",
                "--no-tags",
                "--no-checkout",
                str(source),
                str(project),
            ],
            root,
            env,
        )
        require(
            run(["git", "rev-parse", "HEAD"], project, env) == commit, "Source moved"
        )
        run(["git", "checkout", "--quiet", "HEAD", "--", *SOURCES], project, env)
        require(file_hash(project / LOCK) == file_hash(LOCK), "Lock changed")
        host.application()
        inventory = host.inventory()
        copy_runtime(project, inventory)
        python = project / ".venv/bin/python"
        before = perf_counter()
        run([sys.executable, "-I", "-m", "venv", ".venv"], project, env)
        pip = [
            str(python),
            "-I",
            "-m",
            "pip",
            "--isolated",
            "--disable-pip-version-check",
        ]
        run(
            [
                *pip,
                "install",
                "--no-index",
                "--only-binary=:all:",
                "--require-hashes",
                "--find-links",
                str(wheels.resolve()),
                "-r",
                str(LOCK),
            ],
            project,
            env,
        )
        elapsed = perf_counter() - before
        run([*pip, "check"], project, env)
        versions = json.loads(run([*pip, "list", "--format=json"], project, env))
        actual = {
            re.sub("[-_.]+", "-", r["name"].lower()): r["version"]
            for r in versions
            if r["name"] != "pip"
        }
        require(actual == expected, "Installed versions differ from the lock")
        size = sum(
            p.stat().st_size
            for p in (project / ".venv").rglob("*")
            if p.is_file() and not p.is_symlink()
        )
        probes = []
        for label, exe in (("research", sys.executable), ("fresh", str(python))):
            command = "import sys; sys.path.insert(0,'.'); from deployment.sprint.install_probe import main; main()"
            receipt = run(
                [exe, "-I", "-B", "-c", command], project, fresh_env(root / label)
            )
            probes.append(json.loads(receipt))
        require(
            probes[0] == probes[1]
            and re.fullmatch("[0-9a-f]{64}", probes[0]["digest"]),
            "Independent CPU outputs differ",
        )
        require(not (project / "data/raw").exists(), "Unexpected archive")
        record = {
            "started": start,
            "finished": datetime.now(UTC).isoformat(),
            "commit": commit,
            "sha256": bindings(),
            "python": platform.python_version(),
            "platform": "Darwin-arm64",
            "packages": len(actual),
            "venv_bytes": size,
            "install_s": elapsed,
            "private_files": inventory["private_files"],
            "private_bytes": inventory["private_bytes"],
            "matched_cases": probes[0]["cases"],
            "impressions_per_run": probes[0]["impressions"],
            "directions": probes[0]["directions"],
            "cloud": False,
        }
        verify(record)
        return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--wheels",
        type=Path,
        help="Install from local wheels only in a fresh workspace",
    )
    args = parser.parse_args()
    if args.wheels:
        require(not REPORT.exists(), "Preserve completed installation evidence")
        record = measure(args.wheels)
        with REPORT.open("x") as f:
            json.dump(record, f, indent=2, allow_nan=False)
            f.write("\n")
    verify(json.loads(REPORT.read_text()))
    print("Verified matched CPU installation evidence. No live services.")


if __name__ == "__main__":
    main()
