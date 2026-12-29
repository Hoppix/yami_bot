"""sqlite store for the dashboard: what happened (events) and how the bot is doing (status samples)"""

import sqlite3
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    ts INTEGER NOT NULL,
    kind TEXT NOT NULL,
    user TEXT,
    channel TEXT,
    detail TEXT
);
CREATE INDEX IF NOT EXISTS events_kind_ts ON events (kind, ts);
CREATE TABLE IF NOT EXISTS status (
    ts INTEGER NOT NULL,
    latency_ms REAL,
    guilds INTEGER,
    users INTEGER
);
CREATE INDEX IF NOT EXISTS status_ts ON status (ts);
"""

_connection: sqlite3.Connection | None = None


def connect(db_path: str) -> sqlite3.Connection:
    if db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path, isolation_level=None)
    # WAL so grafana can read while the bot writes
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA busy_timeout=5000")
    connection.executescript(SCHEMA)
    return connection


def open_database(db_path: str) -> sqlite3.Connection:
    global _connection
    _connection = connect(db_path)
    return _connection


def record_event(
    kind: str,
    user: str | None = None,
    channel: str | None = None,
    detail: str | None = None,
    ts: int | None = None,
) -> None:
    if _connection is None:
        return
    _connection.execute(
        "INSERT INTO events (ts, kind, user, channel, detail) VALUES (?, ?, ?, ?, ?)",
        (ts if ts is not None else int(time.time()), kind, user, channel, detail),
    )


def record_status(latency_ms: float | None, guilds: int, users: int) -> None:
    if _connection is None:
        return
    _connection.execute(
        "INSERT INTO status (ts, latency_ms, guilds, users) VALUES (?, ?, ?, ?)",
        (int(time.time()), latency_ms, guilds, users),
    )
