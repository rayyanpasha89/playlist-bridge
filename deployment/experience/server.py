"""Loopback-only listener and laboratory. No external calls, logs or credentials."""

import os
from concurrent.futures import TimeoutError
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from deployment.day14.api import decode
from deployment.experience.catalog import Shelf
from deployment.experience.research import research
from deployment.experience.tracing import trace
from deployment.studio.contract import WARM, validate
from deployment.studio.server import ASSETS, Handler, Server
from deployment.studio.server_fast import editor

WEB = Path(__file__).with_name("web")
FILES = {
    "/": (WEB / "index.html", "text/html"),
    "/sleeve.svg": (ASSETS / "sleeve.svg", "image/svg+xml"),
}
for stem in ("main", "lab", "player", "art"):
    FILES[f"/{stem}.js"] = (WEB / f"{stem}.js", "text/javascript")
FILES["/style.css"] = (WEB / "style.css", "text/css")
VERSION = "bridge/2"


class BridgeHandler(Handler):
    def send_header(self, keyword, value):
        if keyword == "Content-Security-Policy":
            value += "; style-src 'self' 'unsafe-inline'; frame-src https://embed.music.apple.com; media-src 'self' blob:; connect-src 'self'"
        super().send_header(keyword, value)

    def reply(self, status, data, mime="application/json"):
        super().reply(
            status,
            {"version": VERSION, **data} if isinstance(data, dict) else data,
            mime,
        )

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {"error": "origin"})
        try:
            if self.path in FILES:
                path, mime = FILES[self.path]
                return self.reply(200, path.read_bytes(), mime)
            if self.path == "/v1/start":
                return self.reply(
                    200,
                    {**self.srv.studio.initial(), "tags": list(self.srv.shelf.columns)},
                )
            if self.path == "/v1/health":
                return self.reply(200, {"ready": True})
            if self.path == "/v1/research":
                return self.reply(200, research())
        except (ValueError, OSError, LookupError, TypeError):
            return self.reply(503, {"error": "unavailable"})
        self.reply(404, {"error": "missing"})

    def do_POST(self):
        if self.path != "/v1/browse":
            return super().do_POST()
        if not self.allowed():
            return self.reply(403, {"error": "origin"})
        try:
            if (
                self.headers.get_content_type() != "application/json"
                or len(self.headers.get_all("Content-Type", [])) != 1
                or self.headers.get_all("Transfer-Encoding")
                or len(self.headers.get_all("Content-Length", [])) != 1
            ):
                raise ValueError("headers")
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 2048:
                raise ValueError("length")
            data = decode(self.rfile.read(size))
            if not self.srv.browse_gate.acquire(blocking=False):
                return self.reply(503, {"error": "busy"})
            try:
                result = self.srv.shelf.page(data)
            finally:
                self.srv.browse_gate.release()
            self.reply(200, result)
        except (ValueError, TypeError, RecursionError, TimeoutError):
            self.reply(400, {"error": "input"})


class Bridge(Server):
    def __init__(self, studio, port=8508):
        from threading import BoundedSemaphore

        self.shelf = Shelf(studio)
        self.browse_gate = BoundedSemaphore(3)
        super().__init__(studio, port, timeout=2)
        self.RequestHandlerClass = BridgeHandler

    def prepare(self, mode, ends):
        result = self.studio.recommend(mode, ends)
        validate(result, mode, ends, self.studio.songs)
        journey = trace(self.studio, mode, ends, result) if mode in WARM else None
        return {**result, "journey": journey}

    def build(self, mode, ends):
        start = perf_counter()
        result = None
        if self.gate.acquire(blocking=False):
            job = self.worker.submit(self.prepare, mode, ends)
            job.add_done_callback(lambda _: self.gate.release())
            try:
                result = job.result(timeout=self.limit)
            except TimeoutError:
                pass
        if result is None:
            result = self.studio.popular(ends if mode in WARM else (), fallback=True)
            validate(result, mode, ends, self.studio.songs)
        return {
            **result,
            "request_id": uuid4().hex,
            "server_ms": round((perf_counter() - start) * 1000, 3),
        }


def main():
    os.umask(0o077)
    with Bridge(editor()) as app:
        print("Discover + Lab on http://" + app.host + "/", flush=True)
        try:
            app.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
