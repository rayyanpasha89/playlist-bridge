"""Bounded, loopback-only presentation server. No credentials or cloud clients."""

import json
import os
import re
import threading
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import perf_counter, time
from urllib.parse import urlsplit

from .contract import CLICK, INPUT, OUTPUT, VERSION, address, check, encode


class Service:
    def __init__(
        self, engine, timeout=0.25, events=Path("artifacts/day14/clicks.jsonl")
    ):
        if not (0 < timeout <= 10):
            raise ValueError("Invalid deadline")
        self.engine = engine
        self.timeout = timeout
        self.events = events
        self.spare = threading.BoundedSemaphore(1)
        self.worker = ThreadPoolExecutor(1)
        self.issued = OrderedDict()
        self.lock = threading.Lock()

    def recommend(self, body):
        start = perf_counter()
        check("request", body)
        if self.spare.acquire(blocking=False):
            task = self.worker.submit(self.engine, body)
            task.add_done_callback(lambda _: self.spare.release())
            try:
                out = task.result(timeout=self.timeout)
            except TimeoutError:
                out = self.engine.defaults(body, start)
        else:
            out = self.engine.defaults(body, start)
        check("response", out)
        if out["route"] in ("blend", "tags"):
            with self.lock:
                self.issued[out["request_id"]] = out["route"]
                if len(self.issued) > 512:
                    self.issued.popitem(last=False)
        return out

    def click(self, body):
        check("click", body)
        token = body["request_id"]
        with self.lock:
            if token not in self.issued:
                raise ValueError("Unknown or duplicate")
            event = {
                "at": int(time()),
                "route": self.issued[token],
                "position": body["position"],
            }
            self.events.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            fd = os.open(
                self.events,
                os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW,
                0o600,
            )
            with os.fdopen(fd, "ab") as out:
                out.write(encode(event) + b"\n")
            del self.issued[token]
        return {"version": VERSION, "recorded": True}


def decode(raw):
    def unique(kvs):
        fields = dict(kvs)
        if len(fields) != len(kvs):
            raise ValueError("Duplicate key")
        return fields

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


class BridgeServer(ThreadingHTTPServer):
    service: Service
    host: str
    origin: str


class Handler(BaseHTTPRequestHandler):
    @property
    def bridge_server(self) -> BridgeServer:
        if not isinstance(self.server, BridgeServer):
            raise TypeError("Invalid server")
        return self.server

    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True
    timeout = 5

    def log_message(self, format: str, *args) -> None:
        pass

    def allowed(self):
        origin = self.headers.get("Origin")
        return (
            origin is None
            or (self.bridge_server.origin and self.bridge_server.origin == origin)
        ) and self.headers.get("Host") == self.bridge_server.host

    def send_json(self, status, obj):
        body = encode(obj)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if self.headers.get("Origin") and self.allowed():
            self.send_header("Access-Control-Allow-Origin", self.bridge_server.origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        if status >= 400:
            self.close_connection = True
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def fail(self, status):
        self.send_json(status, {"version": VERSION, "error": status})

    def do_OPTIONS(self):
        if not self.allowed():
            return self.fail(403)
        self.send_json(200, {"version": VERSION})

    def do_GET(self):
        if not self.allowed():
            return self.fail(403)
        if self.path == "/v1/health":
            return self.send_json(200, {"version": VERSION, "ready": True})
        if self.path == "/v1/schema":
            return self.send_json(
                200, {"request": INPUT, "response": OUTPUT, "click": CLICK}
            )
        self.fail(404)

    def do_POST(self):
        if not self.allowed():
            return self.fail(403)
        if self.path not in ("/v1/bridges", "/v1/click"):
            return self.fail(404)
        if self.headers.get_content_type() != "application/json":
            return self.fail(415)
        if (
            self.headers.get("Transfer-Encoding")
            or len(self.headers.get_all("Content-Length", [])) != 1
        ):
            return self.fail(400)
        try:
            n = int(self.headers["Content-Length"])
            if not 0 < n <= 4096:
                return self.fail(413)
            raw = self.rfile.read(n)
            if len(raw) != n:
                raise ValueError()
            data = decode(raw)
            check("click" if self.path.endswith("click") else "request", data)
        except (ValueError, RecursionError, TimeoutError):
            return self.fail(400)
        try:
            service = self.bridge_server.service
            if self.path.endswith("click"):
                try:
                    out = service.click(data)
                except ValueError:
                    return self.fail(409)
            else:
                out = service.recommend(data)
        except (
            ValueError,
            RuntimeError,
            LookupError,
            OSError,
            ArithmeticError,
            TypeError,
        ):
            # Do not return service exceptions, input terms or private paths.
            return self.fail(503)
        self.send_json(200, out)


def server(engine, port, *, origin="", **settings):
    if origin and not re.fullmatch(
        r"http://(localhost|127\.0\.0\.1):[0-9]{1,5}", origin
    ):
        raise ValueError("Invalid browser origin")
    svc = BridgeServer(("127.0.0.1", port), Handler)
    svc.host = "127.0.0.1:" + str(svc.server_port)
    svc.origin = origin
    svc.service = Service(engine, **settings)
    return svc


if __name__ == "__main__":
    from .engine import Engine

    port = urlsplit(address()).port
    with server(
        Engine(),
        port,
        origin=os.getenv("PB_DAY14_ORIGIN", ""),
        timeout=float(os.getenv("PB_DAY14_TIMEOUT_MS") or "250") / 1000,
    ) as http:
        print("Verified local Day 14 service ready", flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            http.service.worker.shutdown()
