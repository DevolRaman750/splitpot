"""Date and time helpers.

``spent_at`` is stored as a local, timezone-free timestamp in the form
``YYYY-MM-DDTHH:MM:SS`` because people record "dinner on Friday at 8pm", not
an instant in UTC. ``created_at`` fields are UTC and end in ``Z``.
"""

from __future__ import annotations

import calendar
import re
from datetime import date, datetime, timezone
from typing import Optional, Tuple

from .errors import ValidationError

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?$")
_MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today() -> date:
    return date.today()


def parse_date(value: object, field: str = "date") -> date:
    if not isinstance(value, str) or not _DATE_RE.match(value.strip()):
        raise ValidationError(f"{field} must be a date like 2026-03-31", field=field)
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        raise ValidationError(f"{field} is not a real calendar date", field=field) from None


def optional_date(value: object, field: str) -> Optional[date]:
    if value is None or value == "":
        return None
    return parse_date(value, field)


def normalize_spent_at(value: object, field: str = "spent_at") -> str:
    """Accept ``2026-03-31``, ``2026-03-31 19:30`` or ``2026-03-31T19:30:05``
    and return ``2026-03-31T19:30:05`` style text. A bare date means midnight."""
    if isinstance(value, datetime):
        return value.replace(microsecond=0, tzinfo=None).isoformat()
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day).isoformat()
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be a date or date-time string", field=field)
    text = value.strip()
    if _DATE_RE.match(text):
        return datetime.combine(parse_date(text, field), datetime.min.time()).isoformat()
    if _DATETIME_RE.match(text):
        try:
            parsed = datetime.fromisoformat(text.replace(" ", "T"))
        except ValueError:
            raise ValidationError(f"{field} is not a real date and time", field=field) from None
        return parsed.replace(microsecond=0).isoformat()
    raise ValidationError(
        f"{field} must look like 2026-03-31 or 2026-03-31T19:30 (no timezone)", field=field
    )


def parse_month(value: object, field: str = "month") -> Tuple[int, int]:
    if not isinstance(value, str):
        raise ValidationError(f"{field} must look like 2026-03", field=field)
    match = _MONTH_RE.match(value.strip())
    if not match:
        raise ValidationError(f"{field} must look like 2026-03", field=field)
    year, month = int(match.group(1)), int(match.group(2))
    if not 1 <= month <= 12:
        raise ValidationError(f"{field} has an invalid month", field=field)
    return year, month


def month_bounds(year: int, month: int) -> Tuple[date, date]:
    """First and last calendar day of a month."""
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)
