"""Exceptions shared by the service layer and the HTTP API.

Every error carries an HTTP status and a short machine-readable code so the
API can turn it into a JSON response without knowing where it came from.
"""

from __future__ import annotations

from typing import Optional


class SplitpotError(Exception):
    status = 400
    code = "bad_request"

    def __init__(self, message: str, *, field: Optional[str] = None) -> None:
        super().__init__(message)
        self.message = message
        self.field = field

    def to_dict(self) -> dict:
        body = {"code": self.code, "message": self.message}
        if self.field:
            body["field"] = self.field
        return body


class ValidationError(SplitpotError):
    status = 422
    code = "validation_error"


class NotFound(SplitpotError):
    status = 404
    code = "not_found"


class Conflict(SplitpotError):
    status = 409
    code = "conflict"
