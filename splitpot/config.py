"""Runtime settings, read from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping, Optional


@dataclass(frozen=True)
class Settings:
    db_path: str = "splitpot.db"
    host: str = "127.0.0.1"
    port: int = 8000
    default_currency: str = "USD"
    page_size: int = 20
    max_page_size: int = 100


def _int(env: Mapping[str, str], key: str, default: int) -> int:
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{key} must be a whole number, got {raw!r}") from exc
    if value <= 0:
        raise ValueError(f"{key} must be greater than zero, got {value}")
    return value


def load_settings(env: Optional[Mapping[str, str]] = None) -> Settings:
    env = os.environ if env is None else env
    settings = Settings(
        db_path=env.get("SPLITPOT_DB", Settings.db_path),
        host=env.get("SPLITPOT_HOST", Settings.host),
        port=_int(env, "SPLITPOT_PORT", Settings.port),
        default_currency=env.get("SPLITPOT_CURRENCY", Settings.default_currency).upper(),
        page_size=_int(env, "SPLITPOT_PAGE_SIZE", Settings.page_size),
        max_page_size=_int(env, "SPLITPOT_MAX_PAGE_SIZE", Settings.max_page_size),
    )
    if settings.page_size > settings.max_page_size:
        raise ValueError("SPLITPOT_PAGE_SIZE cannot be larger than SPLITPOT_MAX_PAGE_SIZE")
    return settings
