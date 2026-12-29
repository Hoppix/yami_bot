import json
import sqlite3
import time
from pathlib import Path

import pytest

from storage import database
from storage.logfile_import import parse_line
from utility import machine

DASHBOARD = json.loads((Path(__file__).parent.parent / "grafana" / "dashboards" / "yami.json").read_text())
PANELS = [panel for panel in DASHBOARD["panels"] if panel["type"] != "row"]


def test_parses_voice_switch() -> None:
    event = parse_line("2026-12-28 23:15:16,917: User: amilisia switched from: general to: Svens Nerdhöhle")
    assert event == {
        "ts": 1798499716,
        "kind": "voice_switch",
        "user": "amilisia",
        "channel": "Svens Nerdhöhle",
        "detail": "general",
    }


def test_parses_old_command_format() -> None:
    event = parse_line("Fri, 27 Nov 2026 16:11:24 GMT: Event tigger command: <help> at Fri, 27 Nov 2026 16:11:24 GMT")
    assert event is not None
    assert (event["kind"], event["detail"], event["user"]) == ("command", "help", None)


def test_parses_new_command_format() -> None:
    event = parse_line("2026-11-30 13:47:27,287: Event trigger command: </wwi start> by hoppix")
    assert event is not None
    assert (event["kind"], event["detail"], event["user"]) == ("command", "wwi start", "hoppix")


def test_skips_unknown_lines() -> None:
    assert parse_line("2026-11-30 13:47:27,287: something else") is None


@pytest.fixture
def connection():
    connection = database.open_database(":memory:")
    database.record_event("startup", detail="1.2.3")
    database.record_event("command", user="hoppix", detail="wwi start")
    database.record_event("error", user="hoppix", detail="Error in command /wwi start: boom")
    database.record_event("voice_join", user="hoppix", channel="general")
    database.record_event("voice_switch", user="hoppix", channel="afk", detail="general")
    database.record_event("presence_online", user="hoppix")
    database.record_event("member_join", user="newbie", detail="server")
    database.record_status(
        42.0, 3, 120, {"cpu_temp_c": 51.2, "load_1m": 0.3, "memory_used_percent": 55.0, "disk_used_percent": 11.0}
    )
    return connection


@pytest.mark.parametrize("panel", PANELS, ids=[panel["title"] for panel in PANELS])
def test_dashboard_queries_run(connection, panel) -> None:
    """what grafana does before the plugin runs the query"""
    now_ms = int(time.time() * 1000)
    query = panel["targets"][0]["queryText"]
    query = query.replace("$__from", str(now_ms - 86400_000)).replace("$__to", str(now_ms + 60_000))
    assert connection.execute(query).fetchall()


def test_adds_machine_columns_to_an_old_status_table() -> None:
    connection = sqlite3.connect(":memory:")
    connection.execute("CREATE TABLE status (ts INTEGER NOT NULL, latency_ms REAL, guilds INTEGER, users INTEGER)")
    database.add_missing_columns(connection)
    columns = {row[1] for row in connection.execute("PRAGMA table_info(status)")}
    assert set(database.MACHINE_COLUMNS) <= columns


def test_reads_machine_stats() -> None:
    stats = machine.read_machine_stats()
    assert stats["load_1m"] is not None and stats["load_1m"] >= 0
    assert 0 < stats["memory_used_percent"] < 100
