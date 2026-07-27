import argparse
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


def connect(database: Path) -> sqlite3.Connection:
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database)
    connection.execute(
        """CREATE TABLE IF NOT EXISTS emotional_events (
        event_id TEXT PRIMARY KEY,
        recorded_at TEXT NOT NULL,
        emotion TEXT NOT NULL,
        intensity INTEGER NOT NULL CHECK(intensity BETWEEN 1 AND 10),
        journal_text TEXT NOT NULL)"""
    )
    return connection


def add_event(database: Path, emotion: str, intensity: int, text: str) -> str:
    emotion = emotion.strip().lower()
    if not emotion or not text.strip():
        raise ValueError("Emotion and text are required")
    if not 1 <= intensity <= 10:
        raise ValueError("Intensity must be between 1 and 10")
    event_id = str(uuid4())
    connection = connect(database)
    try:
        connection.execute(
            "INSERT INTO emotional_events VALUES (?, ?, ?, ?, ?)",
            (event_id, datetime.now(timezone.utc).isoformat(), emotion, intensity, text.strip()),
        )
        connection.commit()
    finally:
        connection.close()
    return event_id


def summarize(database: Path) -> list[tuple[str, int, float]]:
    connection = connect(database)
    try:
        return connection.execute(
            """SELECT emotion, COUNT(*), ROUND(AVG(intensity), 2)
               FROM emotional_events GROUP BY emotion ORDER BY COUNT(*) DESC, emotion"""
        ).fetchall()
    finally:
        connection.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Store and summarize emotional memories.")
    parser.add_argument("--database", default="data/echo.db")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add")
    add.add_argument("--emotion", required=True)
    add.add_argument("--intensity", required=True, type=int)
    add.add_argument("--text", required=True)
    commands.add_parser("summary")
    args = parser.parse_args()
    database = Path(args.database)
    if args.command == "add":
        print(f"Stored event {add_event(database, args.emotion, args.intensity, args.text)}")
    else:
        rows = summarize(database)
        if not rows:
            print("No emotional memories recorded.")
        for emotion, count, average in rows:
            print(f"{emotion}: events={count}, average_intensity={average}")


if __name__ == "__main__":
    main()
