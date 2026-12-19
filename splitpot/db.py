"""SQLite access: one shared connection, a lock, and versioned migrations."""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from typing import Iterator, List, Optional, Sequence, Tuple

MIGRATIONS: List[Tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE groups (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            currency    TEXT NOT NULL,
            created_at  TEXT NOT NULL
        );
        CREATE TABLE members (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id    INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
            name        TEXT NOT NULL,
            email       TEXT,
            created_at  TEXT NOT NULL
        );
        CREATE UNIQUE INDEX members_group_name ON members(group_id, name COLLATE NOCASE);
        CREATE TABLE expenses (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id      INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
            description   TEXT NOT NULL,
            amount        INTEGER NOT NULL CHECK (amount > 0),
            currency      TEXT NOT NULL,
            paid_by       INTEGER NOT NULL REFERENCES members(id),
            split_method  TEXT NOT NULL,
            spent_at      TEXT NOT NULL,
            created_at    TEXT NOT NULL
        );
        CREATE TABLE expense_shares (
            expense_id  INTEGER NOT NULL REFERENCES expenses(id) ON DELETE CASCADE,
            member_id   INTEGER NOT NULL REFERENCES members(id),
            amount      INTEGER NOT NULL CHECK (amount >= 0),
            PRIMARY KEY (expense_id, member_id)
        );
        """,
    ),
    (
        2,
        """
        ALTER TABLE expenses ADD COLUMN category TEXT NOT NULL DEFAULT 'general';
        CREATE INDEX expenses_group_spent ON expenses(group_id, spent_at);
        CREATE TABLE settlements (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id     INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
            from_member  INTEGER NOT NULL REFERENCES members(id),
            to_member    INTEGER NOT NULL REFERENCES members(id),
            amount       INTEGER NOT NULL CHECK (amount > 0),
            currency     TEXT NOT NULL,
            settled_at   TEXT NOT NULL,
            note         TEXT
        );
        """,
    ),
    (
        3,
        """
        CREATE TABLE activity (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id    INTEGER NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
            kind        TEXT NOT NULL,
            message     TEXT NOT NULL,
            created_at  TEXT NOT NULL
        );
        CREATE INDEX activity_group ON activity(group_id, id);
        """,
    ),
]

SCHEMA_VERSION = MIGRATIONS[-1][0]


class Database:
    """A thread-safe wrapper around a single SQLite connection.

    The HTTP server handles requests on several threads, so every statement
    goes through one re-entrant lock. ``transaction()`` can be nested; only the
    outermost block commits or rolls back.
    """

    def __init__(self, path: str = ":memory:") -> None:
        self.path = path
        self._conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._lock = threading.RLock()
        self._depth = 0

    # -- transactions -----------------------------------------------------

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            outermost = self._depth == 0
            if outermost:
                self._conn.execute("BEGIN")
            self._depth += 1
            try:
                yield self._conn
            except BaseException:
                self._depth -= 1
                if outermost:
                    self._conn.execute("ROLLBACK")
                raise
            else:
                self._depth -= 1
                if outermost:
                    self._conn.execute("COMMIT")

    # -- queries ----------------------------------------------------------

    def execute(self, sql: str, params: Sequence = ()) -> sqlite3.Cursor:
        with self._lock:
            return self._conn.execute(sql, params)

    def insert(self, sql: str, params: Sequence = ()) -> int:
        with self._lock:
            cursor = self._conn.execute(sql, params)
            return int(cursor.lastrowid)

    def query(self, sql: str, params: Sequence = ()) -> List[sqlite3.Row]:
        with self._lock:
            return list(self._conn.execute(sql, params).fetchall())

    def query_one(self, sql: str, params: Sequence = ()) -> Optional[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, params).fetchone()

    def scalar(self, sql: str, params: Sequence = ()):
        row = self.query_one(sql, params)
        return None if row is None else row[0]

    # -- schema -----------------------------------------------------------

    def current_version(self) -> int:
        with self._lock:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)"
            )
            row = self._conn.execute("SELECT MAX(version) FROM schema_version").fetchone()
            return int(row[0] or 0)

    def migrate(self) -> List[int]:
        """Apply any migrations newer than the stored version. Returns the
        versions that were applied."""
        applied = []
        with self._lock:
            current = self.current_version()
            for version, script in MIGRATIONS:
                if version <= current:
                    continue
                # executescript() commits on its own, so the version row goes in
                # the same script to keep the two in step.
                self._conn.executescript(
                    "BEGIN;\n"
                    + script
                    + f"\nINSERT INTO schema_version (version) VALUES ({version});\nCOMMIT;"
                )
                applied.append(version)
        return applied

    def close(self) -> None:
        with self._lock:
            self._conn.close()


def open_database(path: str) -> Database:
    db = Database(path)
    db.migrate()
    return db
