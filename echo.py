import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from uuid import uuid4


SCHEMA_VERSION = 2


def connect(database: Path) -> sqlite3.Connection:
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database)
    connection.execute(
        """CREATE TABLE IF NOT EXISTS emotional_events (
        event_id TEXT PRIMARY KEY,
        recorded_at TEXT NOT NULL,
        emotion TEXT NOT NULL,
        intensity INTEGER NOT NULL CHECK(intensity BETWEEN 1 AND 10),
        journal_text TEXT NOT NULL,
        source TEXT NOT NULL DEFAULT 'cli')"""
    )
    columns = {
        row[1] for row in connection.execute("PRAGMA table_info(emotional_events)")
    }
    if "source" not in columns:
        connection.execute(
            "ALTER TABLE emotional_events ADD COLUMN source TEXT NOT NULL DEFAULT 'cli'"
        )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS schema_metadata (version INTEGER NOT NULL)"
    )
    connection.execute("DELETE FROM schema_metadata")
    connection.execute("INSERT INTO schema_metadata VALUES (?)", (SCHEMA_VERSION,))
    connection.commit()
    return connection


def normalize_event(event: dict[str, Any], source: str) -> dict[str, Any]:
    emotion = str(event.get("emotion", "")).strip().lower()
    text = str(event.get("journal_text", event.get("text", ""))).strip()
    try:
        intensity = int(event.get("intensity"))
    except (TypeError, ValueError) as error:
        raise ValueError("Intensity must be an integer between 1 and 10") from error
    if not emotion or not text:
        raise ValueError("Emotion and journal text are required")
    if not 1 <= intensity <= 10:
        raise ValueError("Intensity must be between 1 and 10")
    recorded_at = str(event.get("recorded_at") or datetime.now(timezone.utc).isoformat())
    try:
        datetime.fromisoformat(recorded_at.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("recorded_at must be an ISO-8601 timestamp") from error
    return {
        "event_id": str(event.get("event_id") or uuid4()),
        "recorded_at": recorded_at,
        "emotion": emotion,
        "intensity": intensity,
        "journal_text": text,
        "source": source,
    }


def insert_events(database: Path, events: Iterable[dict[str, Any]], source: str) -> dict[str, int]:
    valid: list[dict[str, Any]] = []
    invalid = 0
    for event in events:
        try:
            valid.append(normalize_event(event, source))
        except ValueError:
            invalid += 1
    connection = connect(database)
    try:
        before = connection.total_changes
        connection.executemany(
            """INSERT OR IGNORE INTO emotional_events
               (event_id, recorded_at, emotion, intensity, journal_text, source)
               VALUES (:event_id, :recorded_at, :emotion, :intensity, :journal_text, :source)""",
            valid,
        )
        inserted = connection.total_changes - before
        connection.commit()
    finally:
        connection.close()
    return {"received": len(valid) + invalid, "inserted": inserted, "invalid": invalid, "duplicates": len(valid) - inserted}


def add_event(database: Path, emotion: str, intensity: int, text: str) -> str:
    event = normalize_event(
        {"emotion": emotion, "intensity": intensity, "journal_text": text}, "cli"
    )
    result = insert_events(database, [event], "cli")
    if result["inserted"] != 1:
        raise RuntimeError("Event was not inserted")
    return event["event_id"]


def import_jsonl(database: Path, path: Path) -> dict[str, int]:
    events = []
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                events.append({"_invalid_line": line_number})
    return insert_events(database, events, f"jsonl:{path.name}")


def export_jsonl(database: Path, path: Path) -> int:
    connection = connect(database)
    try:
        columns = ["event_id", "recorded_at", "emotion", "intensity", "journal_text", "source"]
        rows = connection.execute(
            f"SELECT {', '.join(columns)} FROM emotional_events ORDER BY recorded_at"
        ).fetchall()
    finally:
        connection.close()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as target:
        for row in rows:
            target.write(json.dumps(dict(zip(columns, row))) + "\n")
    return len(rows)


def summarize(database: Path) -> list[tuple[str, int, float]]:
    connection = connect(database)
    try:
        return connection.execute(
            """SELECT emotion, COUNT(*), ROUND(AVG(intensity), 2)
               FROM emotional_events GROUP BY emotion ORDER BY COUNT(*) DESC, emotion"""
        ).fetchall()
    finally:
        connection.close()


def quality_report(database: Path) -> dict[str, Any]:
    connection = connect(database)
    try:
        total = connection.execute("SELECT COUNT(*) FROM emotional_events").fetchone()[0]
        duplicate_texts = connection.execute(
            """SELECT COUNT(*) FROM (
               SELECT recorded_at, journal_text FROM emotional_events
               GROUP BY recorded_at, journal_text HAVING COUNT(*) > 1)"""
        ).fetchone()[0]
        sources = dict(
            connection.execute(
                "SELECT source, COUNT(*) FROM emotional_events GROUP BY source"
            ).fetchall()
        )
    finally:
        connection.close()
    return {
        "schema_version": SCHEMA_VERSION,
        "total_events": total,
        "duplicate_timestamp_text_groups": duplicate_texts,
        "events_by_source": sources,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest and analyze emotional-memory events.")
    parser.add_argument("--database", default="data/echo.db")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add")
    add.add_argument("--emotion", required=True)
    add.add_argument("--intensity", required=True, type=int)
    add.add_argument("--text", required=True)
    ingest = commands.add_parser("import")
    ingest.add_argument("path")
    export = commands.add_parser("export")
    export.add_argument("path")
    commands.add_parser("summary")
    commands.add_parser("quality")
    args = parser.parse_args()
    database = Path(args.database)
    if args.command == "add":
        print(f"Stored event {add_event(database, args.emotion, args.intensity, args.text)}")
    elif args.command == "import":
        print(json.dumps(import_jsonl(database, Path(args.path))))
    elif args.command == "export":
        print(f"Exported {export_jsonl(database, Path(args.path))} events")
    elif args.command == "quality":
        print(json.dumps(quality_report(database), indent=2))
    else:
        for emotion, count, average in summarize(database):
            print(f"{emotion}: events={count}, average_intensity={average}")


if __name__ == "__main__":
    main()
