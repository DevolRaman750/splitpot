"""Request and response objects, independent of any web server.

Keeping these plain makes the API easy to test: a test builds a ``Request``,
calls ``ApiApp.handle`` and inspects the ``Response`` without opening a socket.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, Mapping, Optional
from urllib.parse import parse_qsl, urlsplit

from ..errors import SplitpotError

JSON_TYPE = "application/json; charset=utf-8"
MAX_BODY_BYTES = 1_000_000


class BadRequest(SplitpotError):
    status = 400
    code = "bad_request"


class MethodNotAllowed(SplitpotError):
    status = 405
    code = "method_not_allowed"


class PayloadTooLarge(SplitpotError):
    status = 413
    code = "payload_too_large"


@dataclass
class Request:
    method: str
    path: str
    query: Dict[str, str] = field(default_factory=dict)
    headers: Mapping[str, str] = field(default_factory=dict)
    body: bytes = b""
    params: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(cls, method: str, target: str, *, body: bytes = b"",
              headers: Optional[Mapping[str, str]] = None) -> "Request":
        parts = urlsplit(target)
        query = dict(parse_qsl(parts.query, keep_blank_values=True))
        return cls(method=method.upper(), path=parts.path or "/", query=query,
                   headers=dict(headers or {}), body=body)

    def json(self) -> Any:
        if not self.body:
            return {}
        if len(self.body) > MAX_BODY_BYTES:
            raise PayloadTooLarge("request body is too large")
        try:
            return json.loads(self.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise BadRequest("request body is not valid JSON") from None


@dataclass
class Response:
    status: int = 200
    body: bytes = b""
    content_type: str = JSON_TYPE
    headers: Dict[str, str] = field(default_factory=dict)

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8")) if self.body else None

    @property
    def text(self) -> str:
        return self.body.decode("utf-8")


def json_response(data: Any, status: int = 200) -> Response:
    body = json.dumps(data, ensure_ascii=False, indent=None, separators=(",", ":"))
    return Response(status=status, body=body.encode("utf-8"))


def no_content() -> Response:
    return Response(status=204, body=b"", content_type="text/plain")


def error_response(error: SplitpotError) -> Response:
    return json_response({"error": error.to_dict()}, status=error.status)
