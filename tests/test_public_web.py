"""Public code and aggregate cards only. No model or account needed."""

import json
from html.parser import HTMLParser
from pathlib import Path

from deployment.studio.evidence import cards

WEB = Path("web")
FILES = {
    ".nojekyll",
    "index.html",
    "style.css",
    "tape.svg",
    "music.js",
    "app.js",
    "findings.js",
}


def test_only_reviewed_static_public_inputs():
    assert {p.name for p in WEB.iterdir() if p.name != ".DS_Store"} == FILES
    assert all(
        (WEB / name).is_file() and not (WEB / name).is_symlink() for name in FILES
    )
    raw = (WEB / "findings.js").read_text()
    payload = raw.split("const findings = ", 1)[1].removesuffix(";\n")
    assert json.loads(payload) == cards()
    assert all(
        set(item) == {"group", "stage", "title", "scope", "bars", "note"}
        for item in cards()
    )


def test_offline_assets_and_external_links():
    assets = []
    ids = set()

    class Audit(HTMLParser):
        def handle_starttag(self, tag, attrs):
            fields = dict(attrs)
            if "id" in fields:
                assert fields["id"] not in ids
                ids.add(fields["id"])
            if tag in ("script", "img", "link"):
                assets.append(fields["href" if tag == "link" else "src"])
            if tag == "a":
                assert fields["href"].startswith(
                    ("#", "https://github.com/rayyanpasha89/playlist-bridge")
                )

    source = (WEB / "index.html").read_text()
    Audit().feed(source)
    assert set(assets) == FILES - {".nojekyll", "index.html"}
    assert "connect-src 'none'" in source and "form-action 'none'" in source
    script = (WEB / "app.js").read_text()
    assert "https://open.spotify.com/search/" in script
    assert "encodeURIComponent(" in script and ".innerHTML" not in script
