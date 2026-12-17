"""Assemble a reviewed offline defense from two immutable inputs, never a working tree."""

import argparse
import hashlib
import os
import re
from html import escape
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from markdown_it import MarkdownIt

from scripts.offline_kit import LINKS, START, git, page, render, verify_links

PUBLIC = "00ab2bca91c2595ccf00e9d333636ffd6ae2c168"
REVISION = "ab353902c62a8389dc7f509962290cf5d3d50feb"
KIT = Path("artifacts/Playlist-Bridge-Offline-00ab2bc/Playlist-Bridge-Offline.zip")
DIGEST = "095b627f5b384b2342c16e7f0f9a64c7416319880c2806345c107d1a9b97bd0c"
ROOT = "Playlist Bridge/"
DELIVERABLES = {
    "Final.pdf": (
        "Present the slides",
        "24 pages. Close on 13 and keep the rest for questions.",
    ),
    "Final.pptx": (
        "Edit the PowerPoint",
        "Native charts, tables, notes and references.",
    ),
    "Demo-Runbook.pdf": (
        "Run the demonstration",
        "The 100-second path and backup options.",
    ),
    "Cue-Cards.pdf": ("Use the presenter cards", "Three short cards per page."),
    "Viva-Handbook.pdf": (
        "Prepare for questions",
        "72 answers with examples and formulas.",
    ),
}


def permitted():
    names = {
        "README.md",
        "pytest.ini",
        "experiments/registry.csv",
        "experiments/results/experience_v1/browser.json",
        "experiments/results/v2_123/REPORT.md",
        "experiments/results/v2_123/metrics.json",
        "deployment/studio/workshop.py",
        "deployment/studio/workshop/remix.css",
        "deployment/studio/workshop/remix.js",
    }
    for folder, stems, ext in [
        ("deployment/v2", "__init__ check features fit verify", ".py"),
        ("deployment/experience", "__init__ catalog research server tracing", ".py"),
        (
            "deployment/experience/web",
            "art.js index.html lab.js main.js player.js style.css",
            "",
        ),
        (
            "scripts",
            "Start-Bridge.command Start-Workshop.command experience_browser.cjs experience_timing.cjs print_defense.cjs workshop_browser.cjs",
            "",
        ),
        ("tests", "test_experience test_v2_training test_workshop", ".py"),
        (
            "docs",
            "CODEX_HANDOFF acceptance defense_cues final_stage_audit instructor_matrix live_demo master_completion_plan playback presentation_discoveries presenter_guide research_journal research_timeline sprint_readiness studio technical_report v2_protocol viva_handbook",
            ".md",
        ),
    ]:
        names.update(f"{folder}/{s}{ext}" for s in stems.split())
    return names | {
        "output/defense/Playlist-Bridge-" + suffix for suffix in DELIVERABLES
    }


def safe_manifest(path):
    if (
        not path.startswith(ROOT)
        or any(x in ("", ".", "..") for x in path[len(ROOT) :].split("/"))
        or "\\" in path
    ):
        raise ValueError("Unexpected ZIP path")
    return path[len(ROOT) :]


def assemble():
    if hashlib.sha256(KIT.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("The public archive must match the previously verified digest")
    git("merge-base", "--is-ancestor", PUBLIC, REVISION)
    with ZipFile(KIT) as z:
        files = {
            safe_manifest(f.filename): z.read(f)
            for f in z.infolist()
            if f.external_attr >> 28 != 10
        }
        if (
            len(files) != len(z.infolist())
            or files["REVISION.txt"].decode().strip() != PUBLIC
        ):
            raise ValueError("Archive revision, link or duplicate path")
    changes = set(
        git("diff", "--name-only", "-z", PUBLIC, REVISION)
        .decode()
        .rstrip("\0")
        .split("\0")
    )
    if changes != permitted() | {".gitattributes"}:
        raise ValueError("Review the exact changed paths")
    for path in permitted():
        if git("ls-tree", REVISION, "--", path).split()[0] not in (
            b"100644",
            b"100755",
        ):
            raise ValueError("Source is not a regular file")
        data = git("show", REVISION + ":" + path)
        if path.endswith(".html"):
            data = page(
                path,
                "<pre>" + escape(data.decode()) + "</pre>",
                "../" * path.count("/"),
                REVISION,
            )
        if not path.endswith((".pptx", ".pdf")) and re.search(
            rb"AKIA[A-Z0-9]{16}|BEGIN [A-Z ]*PRIVATE KEY|/Users/[^\s\"']+/", data
        ):
            raise ValueError("Unexpected private content")
        files[path] = data
    folder = "deployment/v2/"
    files[folder + "index.html"] = page(
        "Training checks",
        "<h1>Training checks</h1>"
        + "".join(
            f'<p><a href="{PurePosixPath(p).name}">{PurePosixPath(p).name}</a></p>'
            for p in sorted(files)
            if p.startswith(folder)
        ),
        "../../",
        REVISION,
    )
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    for path in list(files):
        if path.endswith(".md"):
            files[path + ".html"] = render(md, path, files, REVISION)
    links = [
        LINKS[0],
        *[
            ("output/defense/Playlist-Bridge-" + key, *text)
            for key, text in DELIVERABLES.items()
        ],
        (
            "docs/instructor_matrix.md.html",
            "Check the rubric",
            "Course requirements, evidence, limitations and slide locations.",
        ),
        (
            "docs/acceptance.md.html",
            "Verify the demonstration",
            "Exact request trace, test results and performance.",
        ),
        (
            "experiments/results/v2_123/REPORT.md.html",
            "Investigate the V2 check",
            "Matched sequence and music models, uncertainty and rejected changes.",
        ),
        *LINKS[1:],
    ]
    body = """<h1>Playlist Bridge</h1><p>Rayyan Pasha · December 18, 2026</p>
<p>Open the editor here without a connection. Its 72 examples and browser rule are independent of the private 85,051-song research app. The latter runs on the prepared Mac. Keep this extracted folder together.</p><div class="start">"""
    body += "".join(
        f'<a href="{path}">{escape(title)}<small>{escape(detail)}</small></a>'
        for path, title, detail in links
    )
    body += """</div><p>Reports and slides work offline. External references require internet. Loopback links require the prepared computer. Private data, model files, course files and recordings are excluded. No cloud connection is needed.</p>"""
    files[START] = page("Playlist Bridge", body, "", REVISION)
    files["REVISION.txt"] = (REVISION + "\n").encode()
    del files["SHA256SUMS.txt"]
    files["SHA256SUMS.txt"] = "".join(
        hashlib.sha256(data).hexdigest() + "  " + p + "\n"
        for p, data in sorted(files.items())
    ).encode()
    verify_links(files)
    return files


def build(target):
    files = assemble()
    target.mkdir(parents=True, exist_ok=False)
    archive = target / "Playlist-Bridge-Defense.zip"
    with ZipFile(archive, "x") as output:
        for path, data in sorted(files.items()):
            entry = ZipInfo(ROOT + path)
            entry.external_attr = 0o100644 << 16
            output.writestr(entry, data, compress_type=ZIP_DEFLATED)
    with ZipFile(archive) as z:
        if z.testzip() is not None or len(z.infolist()) != len(files):
            raise ValueError("Incomplete archive")
        for entry in z.infolist():
            key = safe_manifest(entry.filename)
            dest = target / ROOT / key
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as handle:
                handle.write(z.read(entry))
            if dest.read_bytes() != files[key]:
                raise ValueError("Archive mismatch")
    print(
        len(files), "files verified", hashlib.sha256(archive.read_bytes()).hexdigest()
    )


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    build(parser.parse_args().target)
