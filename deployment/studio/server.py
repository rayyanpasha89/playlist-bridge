"""Serve fixed assets and a versioned, same-origin JSON API on loopback only."""

import argparse
import os
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import BoundedSemaphore
from time import perf_counter

from deployment.day14.api import decode
from deployment.day14.contract import encode
from deployment.studio.contract import SEARCH, validate
from deployment.studio.evidence import cards
from deployment.studio.model import Studio, request

ASSETS = Path(__file__).with_name("web")
FILES = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/app.css": ("app.css", "text/css"),
    "/sleeve.svg": ("sleeve.svg", "image/svg+xml"),
}
VERSION = "studio/1"


class Server(ThreadingHTTPServer):
    def __init__(self, studio, port, timeout=0.25):
        if not 0 < timeout <= 10:
            raise ValueError("Invalid timeout")
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.studio = studio
        self.limit = timeout
        self.gate = BoundedSemaphore(1)
        self.worker = ThreadPoolExecutor(1)

    def server_close(self):
        super().server_close()
        if hasattr(self, "worker"):
            self.worker.shutdown(wait=True)

    def build(self, mode, ends):
        start = perf_counter()
        result = None
        if self.gate.acquire(blocking=False):
            job = self.worker.submit(self.studio.recommend, mode, ends)
            job.add_done_callback(lambda _: self.gate.release())
            try:
                result = job.result(timeout=self.limit)
            except TimeoutError:
                pass
        if result is None:
            result = self.studio.popular(
                ends if mode not in ("popular", "tags") else (), fallback=True
            )
        validate(result, mode, ends, self.studio.songs)
        return {**result, "server_ms": round(1000 * (perf_counter() - start), 3)}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True
    timeout = 5

    def log_message(self, format, *args):
        pass

    @property
    def srv(self) -> Server:
        if not isinstance(self.server, Server):
            raise TypeError("Invalid host")
        return self.server

    def allowed(self):
        return (
            self.headers.get_all("Host") == [self.srv.host]
            and self.headers.get_all("Origin", []) in ([], ["http://" + self.srv.host])
            and (
                self.headers.get("Sec-Fetch-Site", "none") in ("none", "same-origin")
                or (
                    self.command == "GET"
                    and self.path == "/"
                    and self.headers.get("Sec-Fetch-Mode") == "navigate"
                )
            )
        )

    def reply(self, status, data, mime="application/json"):
        body = data if isinstance(data, bytes) else encode({"version": VERSION, **data})
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        if status >= 400:
            self.close_connection = True
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {"error": "origin"})
        if self.path == "/v1/health":
            return self.reply(200, {"ready": True})
        if self.path == "/v1/start":
            return self.reply(200, self.srv.studio.initial())
        if self.path == "/results.json":
            try:
                return self.reply(200, encode(cards()))
            except (OSError, TypeError, LookupError, ValueError):
                return self.reply(503, {"error": "unavailable"})
        if self.path not in FILES:
            return self.reply(404, {"error": "missing"})
        name, mime = FILES[self.path]
        try:
            body = (ASSETS / name).read_bytes()
        except OSError:
            return self.reply(503, {"error": "unavailable"})
        self.reply(200, body, mime)

    def do_POST(self):
        if not self.allowed():
            return self.reply(403, {"error": "origin"})
        if self.path not in ("/v1/build", "/v1/search"):
            return self.reply(404, {"error": "missing"})
        if (
            self.headers.get_content_type() != "application/json"
            or len(self.headers.get_all("Content-Type", [])) != 1
            or self.headers.get_all("Transfer-Encoding")
            or len(self.headers.get_all("Content-Length", [])) != 1
        ):
            return self.reply(400, {"error": "headers"})
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n <= 2048:
                return self.reply(413, {"error": "size"})
            raw = self.rfile.read(n)
            if len(raw) != n:
                raise ValueError()
            data = decode(raw)
            if self.path == "/v1/search":
                if not isinstance(data, dict) or set(data) != {"q"}:
                    raise ValueError()
                result = {"matches": self.srv.studio.catalog.search(data["q"])}
            else:
                mode, ends = request(data, len(self.srv.studio.songs))
        except (ValueError, RecursionError, TimeoutError):
            return self.reply(400, {"error": "input"})
        try:
            if self.path == "/v1/build":
                result = self.srv.build(mode, ends)
            elif not SEARCH.is_valid(result["matches"]):
                raise ValueError("Invalid search result")
            self.reply(200, result)
        except (
            ValueError,
            RuntimeError,
            ArithmeticError,
            TypeError,
            LookupError,
            OSError,
        ):
            self.reply(503, {"error": "unavailable"})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8506)
    args = parser.parse_args()
    os.umask(0o077)
    with Server(Studio(), args.port) as server:
        print("Playlist Bridge ready on http://" + server.host + "/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
