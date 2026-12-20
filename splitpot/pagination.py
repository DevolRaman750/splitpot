"""Page-number pagination for list endpoints (``?page=2&per_page=20``)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Tuple

from .errors import ValidationError


@dataclass(frozen=True)
class Page:
    number: int
    size: int
    total: int

    @property
    def offset(self) -> int:
        return (self.number - 1) * self.size

    @property
    def pages(self) -> int:
        # Use ceiling division so a partially‑filled final page is counted.
        # When total is 0 we still report a single empty page.
        return max(1, -(-self.total // self.size))

    @property
    def has_next(self) -> bool:
        return self.number < self.pages

    @property
    def has_prev(self) -> bool:
        return self.number > 1

    def to_dict(self) -> dict:
        return {
            "page": self.number,
            "per_page": self.size,
            "total": self.total,
            "pages": self.pages,
            "has_next": self.has_next,
            "has_prev": self.has_prev,
        }


def _positive_int(raw: str, field: str) -> int:
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a whole number", field=field) from None
    if value < 1:
        raise ValidationError(f"{field} must be 1 or more", field=field)
    return value


def read_page_params(query: Mapping[str, str], *, default_size: int,
                     max_size: int) -> Tuple[int, int]:
    number = _positive_int(query.get("page", "1"), "page")
    size = _positive_int(query.get("per_page", str(default_size)), "per_page")
    if size > max_size:
        raise ValidationError(f"per_page cannot be more than {max_size}", field="per_page")
    return number, size


def make_page(number: int, size: int, total: int) -> Page:
    page = Page(number=number, size=size, total=total)
    if number > page.pages:
        raise ValidationError(f"page must be between 1 and {page.pages}", field="page")
    return page
