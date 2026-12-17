"""Build a read-only, browsable copy of a reviewed public revision. No app assets from disk."""

import argparse
import hashlib
import io
import json
import posixpath
import re
import subprocess
from html import escape
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit, urlunsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from markdown_it import MarkdownIt

CSS = """
:root {color:#1b1935;background:#f5f6fb;font:17px/1.58 system-ui,sans-serif}
body{max-width:1030px;margin:0 auto;padding:24px 5vw 64px}
h1,h2,h3{line-height:1.2;letter-spacing:-.03em;margin:1.25em 0 .5em}
h1{font-size:clamp(32px,5vw,55px)} h2{margin-top:1.8em} p,li{max-width:82ch}
a{color:#4831bf;text-underline-offset:3px;overflow-wrap:anywhere} a:hover{color:#29148d}
nav{display:flex;gap:16px;font-size:14px;font-weight:650;flex-wrap:wrap}
nav a{text-decoration:none}nav span{margin-left:auto;color:#5c576e}
table{border-collapse:collapse;font-size:.9rem;background:white}th,td{padding:10px 13px;
text-align:left;vertical-align:top;border:1px solid #dadce7;min-width:90px}
th{background:#eae8ff}img{max-width:100%}pre,.table{overflow:auto}
pre,code{background:#e9e9f4;font-size:.9em}pre,details{padding:12px;border-radius:12px}
details{background:white;margin:24px 0}summary{cursor:pointer;font-weight:650}
p,li,td{overflow-wrap:anywhere}.start{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:16px;margin:22px 0}
.start a{display:block;border-radius:14px;padding:18px 20px;text-decoration:none;background:#fff;
border:1px solid #dddeee;font-weight:700}.start small{display:block;font-size:15px;color:#575570;
font-weight:400;margin-top:6px}.start a:first-child{background:#5034cd;color:white}.start a:first-child small{color:#f2eaff}
@media print{body{max-width:none;font-size:11pt;padding:0}nav,details{display:none}h2,h3{break-after:avoid}tr{break-inside:avoid}}
"""
START = "Start Here.html"
LINKS = (
    (
        "web/index.html",
        "Make a mix",
        "Open the web edition. Pick two songs, compare five pairs and export your list.",
    ),
    (
        "docs/final_stage_audit.md.html",
        "Follow Stages 1–3",
        "Trace the instructor requirements from Day 1 through Day 14 and inspect every stage.",
    ),
    (
        "docs/technical_report.md.html",
        "Read the technical report",
        "Data, architecture, evaluation scores, limitations and the frozen release.",
    ),
    (
        "experiments/results/quality_v1/defense.html",
        "Compare the models",
        "Explore the earlier tournament and the gap between finding a song and showing a pair.",
    ),
    (
        "experiments/results/quality_v1/final_checks.md.html",
        "Review lyrics and neural models",
        "See which alternatives were tested and why they stayed experimental.",
    ),
    (
        "experiments/results/studio_v1/selection.md.html",
        "Inspect the speed results",
        "Compare both implementations on the same 200 requests.",
    ),
    (
        "experiments/results/sprint6_v1/walkthrough.html",
        "Inspect classroom results",
        "Saved retrieval and ranking comparisons. No live cloud calls.",
    ),
    (
        "docs/studio_value.md.html",
        "Check the business case",
        "Estimate the extra saves needed to cover costs and design a fair test.",
    ),
    (
        "docs/research_timeline.md.html",
        "Browse the research timeline",
        "Follow the experiments in order and inspect their evidence.",
    ),
)


def page(title, body, prefix, revision):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; base-uri 'none'">
<title>{escape(title)}</title><style>{CSS}</style><body><nav>
<a href="{prefix}Start%20Here.html">Playlist Bridge</a><a href="{prefix}web/index.html">Make a mix</a>
<a href="{prefix}docs/final_stage_audit.md.html">Stages 1–3</a>
<span>Offline copy · {revision[:8]}</span></nav><main>{body}</main></body></html>""".encode()


def render(md, path, files, revision):
    tokens = md.parse(files[path].decode())
    folder = posixpath.dirname(path)
    toc = []
    ids = set()
    for i, token in enumerate(tokens):
        if token.type == "heading_open":
            title = tokens[i + 1].content
            base = re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-")
            slug = base
            suffix = 0
            while slug in ids:
                suffix += 1
                slug = f"{base}-{suffix}"
            token.attrSet("id", slug)
            ids.add(slug)
            if token.tag == "h2":
                toc.append(f'<li><a href="#{escape(slug)}">{escape(title)}</a></li>')
        for part in token.children or []:
            if part.type != "link_open":
                continue
            link = urlsplit(part.attrGet("href"))
            if link.scheme or link.netloc or not link.path:
                continue
            target = posixpath.normpath(posixpath.join(folder, unquote(link.path)))
            if target.endswith(".md") and target in files:
                part.attrSet(
                    "href", urlunsplit(link._replace(path=link.path + ".html"))
                )
            elif target in (".env.example", ".gitignore"):
                part.attrSet("href", link.path + ".txt")
            elif target + "/index.html" in files:
                part.attrSet("href", link.path.rstrip("/") + "/index.html")
    body = md.renderer.render(tokens, md.options, {})
    body = body.replace("<table>", '<div class="table"><table>').replace(
        "</table>", "</table></div>"
    )
    if len(toc) > 3:
        body = (
            "<details><summary>On this page</summary><ol>"
            + "".join(toc)
            + "</ol></details>"
            + body
        )
    return page(path, body, "../" * path.count("/"), revision)


def git(*args):
    return subprocess.check_output(["git", *args])


def public_files(revision):
    """Read the committed tree only. Reject unreviewed local commits and symbolic links."""
    remote = git("rev-parse", "refs/remotes/origin/main").decode().strip()
    if revision != remote:
        raise ValueError("Use the reviewed and published main revision")
    with ZipFile(io.BytesIO(git("archive", "--format=zip", revision))) as archive:
        files = {}
        for item in archive.infolist():
            if item.is_dir():
                continue
            path = item.filename
            parts = PurePosixPath(path).parts
            if item.external_attr >> 28 == 10 or ".." in parts or path.startswith("/"):
                raise ValueError("Unsafe archive member")
            if path in (".env.example", ".gitignore"):
                data = archive.read(item)
                if path == ".env.example" and any(
                    line.strip() and not line.startswith("#") and not line.endswith("=")
                    for line in data.decode().splitlines()
                ):
                    raise ValueError("Nonempty setting in example")
                files[path + ".txt"] = data
                continue
            if path in (".gitattributes", "AGENTS.md"):
                continue
            if (
                parts[0] in ("data", "artifacts", ".agents", ".claude")
                or ".local." in path
            ):
                raise ValueError("Unexpected private file")
            if not path.endswith(
                (
                    ".md",
                    ".py",
                    ".js",
                    ".cjs",
                    ".html",
                    ".css",
                    ".svg",
                    ".png",
                    ".json",
                    ".csv",
                    ".pdf",
                    ".sh",
                    ".command",
                    ".txt",
                    ".lock",
                    ".ipynb",
                    ".nojekyll",
                )
            ):
                raise ValueError("Unreviewed file type")
            data = archive.read(item)
            if path.startswith("deployment/") and path.endswith(".html"):
                # Server templates require a backend. Show their source without running it.
                data = page(
                    path,
                    "<pre>" + escape(data.decode()) + "</pre>",
                    "../" * path.count("/"),
                    revision,
                )
            if path.endswith(".ipynb"):
                notebook = json.loads(data)
                for cell in notebook["cells"]:
                    if cell["cell_type"] == "code":
                        cell.update(outputs=[], execution_count=None)
                data = json.dumps(notebook, ensure_ascii=False, indent=1).encode()
            files[path] = data
    return files


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if "id" in attributes:
            self.ids.add(attributes["id"])
        if tag in ("a", "link", "img", "script"):
            url = attributes.get("href") or attributes.get("src")
            if url:
                self.links.append(urlsplit(url))


def verify_links(files):
    documents = {}
    for name, data in files.items():
        if name.endswith(".html"):
            document = References()
            document.feed(data.decode())
            documents[name] = document
    for name, document in documents.items():
        for link in document.links:
            if link.netloc or link.scheme:
                continue
            path = (
                posixpath.normpath(
                    posixpath.join(posixpath.dirname(name), unquote(link.path))
                )
                if link.path
                else name
            )
            if path not in files or (
                path in documents
                and link.fragment
                and unquote(link.fragment) not in documents[path].ids
            ):
                raise ValueError(f"Unresolved link in {name} to {path}")


def build(target):
    revision = git("rev-parse", "HEAD").decode().strip()
    files = public_files(revision)
    folder = "deployment/day11/"
    entries = sorted(name[len(folder) :] for name in files if name.startswith(folder))
    files[folder + "index.html"] = page(
        "Classroom code",
        "<h1>Classroom code</h1><ul>"
        + "".join(
            f'<li><a href="{escape(name)}">{escape(name)}</a></li>' for name in entries
        )
        + "</ul>",
        "../../",
        revision,
    )
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    for path in list(files):
        if path.endswith(".md"):
            files[path + ".html"] = render(md, path, files, revision)
    links = []
    for path, title, detail in LINKS:
        if path not in files:
            raise ValueError("Missing landing page target")
        links.append(
            f'<a href="{path}">{escape(title)}<small>{escape(detail)}</small></a>'
        )
    body = (
        """<h1>Playlist Bridge</h1><p>Rayyan Pasha · Recommender systems capstone</p>
<p>The web editor works from this folder. It uses 72 independently selected songs and style and energy labels.
The research measurements come from the full private models. Those models and the classroom services
are separate from this copy.</p><div class="start">"""
        + "".join(links)
        + """</div>
<p>Keep the extracted folder together. The editor, tables and reports work offline.
External references and Spotify searches need internet access. Loopback links in the technical notes
require the prepared Mac. Notebook outputs are omitted. Use the public repository for the original code history.</p>"""
    )
    files[START] = page("Playlist Bridge", body, "", revision)
    files["REVISION.txt"] = (revision + "\n").encode()
    files["SHA256SUMS.txt"] = "".join(
        hashlib.sha256(data).hexdigest() + "  " + path + "\n"
        for path, data in sorted(files.items())
    ).encode()
    verify_links(files)
    with ZipFile(target, "x", ZIP_DEFLATED) as archive:
        for path, data in sorted(files.items()):
            item = ZipInfo("Playlist Bridge/" + path)
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data, compress_type=ZIP_DEFLATED)
    with ZipFile(target) as result:
        if len(result.namelist()) != len(files) or any(
            result.read("Playlist Bridge/" + path) != data
            for path, data in files.items()
        ):
            raise ValueError("Incomplete offline copy")
    print(
        len(files),
        "verified members,",
        revision[:8],
        hashlib.sha256(target.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
