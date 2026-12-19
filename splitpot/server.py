"""Serve the JSON API and the web page with ``http.server``.

Good enough for a household or a trip with friends; put it behind a real
reverse proxy before exposing it to the internet.
"""

from __future__ import annotations

import logging
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional, Type

from .api import ApiApp, Request, Response
from .api.http import MAX_BODY_BYTES

log = logging.getLogger("splitpot.server")

STATIC_DIR = Path(__file__).resolve().parent / "web" / "static"


def _static_response(path: str) -> Optional[Response]:
    """Serve ``/`` and ``/static/*`` from the package's web folder."""
    if path in ("/", "/index.html"):
        relative = "index.html"
    elif path.startswith("/static/"):
        relative = path[len("/static/"):]
    else:
        return None
    target = (STATIC_DIR / relative).resolve()
    if STATIC_DIR not in target.parents or not target.is_file():
        return Response(status=404, body=b"not found", content_type="text/plain")
    content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    if content_type.startswith("text/") or content_type == "application/javascript":
        content_type += "; charset=utf-8"
    return Response(status=200, body=target.read_bytes(), content_type=content_type,
                    headers={"Cache-Control": "no-cache"})


def make_handler(api: ApiApp, quiet: bool = False) -> Type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        server_version = "splitpot"
        protocol_version = "HTTP/1.1"

        def _dispatch(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY_BYTES:
                self._send(Response(status=413, body=b'{"error":{"code":"payload_too_large",'
                                                     b'"message":"request body is too large"}}'))
                return
            body = self.rfile.read(length) if length else b""
            request = Request.build(self.command, self.path, body=body,
                                    headers=dict(self.headers.items()))
            response = None
            if request.method == "GET":
                response = _static_response(request.path)
            if response is None:
                response = api.handle(request)
            self._send(response)

        def _send(self, response: Response) -> None:
            self.send_response(response.status)
            self.send_header("Content-Type", response.content_type)
            self.send_header("Content-Length", str(len(response.body)))
            for key, value in response.headers.items():
                self.send_header(key, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(response.body)

        do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = _dispatch

        def log_message(self, fmt: str, *args) -> None:  # noqa: N802 - stdlib name
            if not quiet:
                log.info("%s - %s", self.address_string(), fmt % args)

    return Handler


def make_server(api: ApiApp, host: str, port: int, quiet: bool = False) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_handler(api, quiet=quiet))
    server.daemon_threads = True
    return server


def serve(api: ApiApp, host: str, port: int) -> None:
    server = make_server(api, host, port)
    actual_host, actual_port = server.server_address[:2]
    print(f"Splitpot is running on http://{actual_host}:{actual_port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping.")
    finally:
        server.server_close()
