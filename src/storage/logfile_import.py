"""
one time import of the old text logfile into the events table:
uv run src/storage/logfile_import.py <log.txt> <yami.db>
"""

import re
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from storage import database

# both formats the logfile was written in, always UTC
LINE_FORMATS = [
    (re.compile(r"^(\w{3}, \d{2} \w{3} \d{4} \d{2}:\d{2}:\d{2}) GMT: (.*)$"), "%a, %d %b %Y %H:%M:%S"),
    (re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d{3}: (.*)$"), "%Y-%m-%d %H:%M:%S"),
]

MESSAGES = [
    (re.compile(r"^User: (?P<user>\S+) joined channel: (?P<channel>.*)$"), "voice_join"),
    (re.compile(r"^User: (?P<user>\S+) left channel: (?P<channel>.*)$"), "voice_leave"),
    (re.compile(r"^User: (?P<user>\S+) switched from: (?P<detail>.*) to: (?P<channel>.*)$"), "voice_switch"),
    (re.compile(r"^Event trigger command: </(?P<detail>[^>]+)> by (?P<user>\S+)$"), "command"),
    # older versions, without the user
    (re.compile(r"^Event t(?:r)?igger command: <(?P<detail>[^>/]+)> at "), "command"),
    (re.compile(r"^(?P<detail>Error in command .*)$"), "error"),
    (re.compile(r"^(?P<detail>An generic error haz okuued in .*)$"), "error"),
    (re.compile(r"^(?P<detail>Error occurred when adding role .*)$"), "error"),
]


def parse_line(line: str) -> dict | None:
    for line_pattern, date_format in LINE_FORMATS:
        line_match = line_pattern.match(line)
        if line_match is None:
            continue
        timestamp = datetime.strptime(line_match.group(1), date_format).replace(tzinfo=UTC)
        return parse_message(int(timestamp.timestamp()), line_match.group(2))
    return None


def parse_message(ts: int, message: str) -> dict | None:
    for message_pattern, kind in MESSAGES:
        message_match = message_pattern.match(message)
        if message_match is None:
            continue
        fields = message_match.groupdict()
        return {
            "ts": ts,
            "kind": kind,
            "user": fields.get("user"),
            "channel": fields.get("channel"),
            "detail": fields.get("detail"),
        }
    return None


def import_logfile(log_path: str) -> tuple[int, int]:
    imported = skipped = 0
    for line in Path(log_path).read_text(encoding="utf8").splitlines():
        event = parse_line(line)
        if event is None:
            skipped += 1
            continue
        database.record_event(event["kind"], event["user"], event["channel"], event["detail"], event["ts"])
        imported += 1
    return imported, skipped


if __name__ == "__main__":
    database.open_database(sys.argv[2])
    imported, skipped = import_logfile(sys.argv[1])
    print(f"imported {imported}, skipped {skipped} lines")
