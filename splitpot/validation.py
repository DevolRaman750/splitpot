"""Small helpers for validating JSON request bodies."""

from __future__ import annotations

import re
from typing import Any, Mapping, Optional, Sequence

from .errors import ValidationError

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def require_object(body: Any) -> Mapping[str, Any]:
    if not isinstance(body, Mapping):
        raise ValidationError("request body must be a JSON object")
    return body


def require_str(body: Mapping[str, Any], field: str, *, max_len: int = 200) -> str:
    value = body.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} is required", field=field)
    value = " ".join(value.split())
    if len(value) > max_len:
        raise ValidationError(f"{field} must be at most {max_len} characters", field=field)
    return value


def optional_str(body: Mapping[str, Any], field: str, *, max_len: int = 500) -> Optional[str]:
    value = body.get(field)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be text", field=field)
    value = value.strip()
    if not value:
        return None
    if len(value) > max_len:
        raise ValidationError(f"{field} must be at most {max_len} characters", field=field)
    return value


def optional_email(body: Mapping[str, Any], field: str = "email") -> Optional[str]:
    value = optional_str(body, field, max_len=254)
    if value is not None and not _EMAIL_RE.match(value):
        raise ValidationError(f"{field} is not a valid email address", field=field)
    return value.lower() if value else None


def require_id(body: Mapping[str, Any], field: str) -> int:
    value = body.get(field)
    if isinstance(value, bool):
        raise ValidationError(f"{field} must be an id", field=field)
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    if not isinstance(value, int) or value <= 0:
        raise ValidationError(f"{field} must be an id", field=field)
    return value


def choice(body: Mapping[str, Any], field: str, choices: Sequence[str], default: str) -> str:
    value = body.get(field, default)
    if value is None:
        value = default
    if not isinstance(value, str) or value.strip().lower() not in choices:
        raise ValidationError(f"{field} must be one of {', '.join(choices)}", field=field)
    return value.strip().lower()


def query_int(query: Mapping[str, str], field: str) -> Optional[int]:
    raw = query.get(field)
    if raw is None or raw == "":
        return None
    if not raw.isdigit() or int(raw) <= 0:
        raise ValidationError(f"{field} must be an id", field=field)
    return int(raw)
