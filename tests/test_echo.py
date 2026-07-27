import json
import tempfile
import unittest
from pathlib import Path

from echo import (
    add_event,
    export_jsonl,
    import_jsonl,
    quality_report,
    summarize,
)


class EchoTests(unittest.TestCase):
    def test_adds_and_summarizes_events(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "echo.db"
            add_event(database, "Calm", 6, "A productive morning")
            add_event(database, "calm", 8, "Finished a project")
            self.assertEqual(summarize(database), [("calm", 2, 7.0)])
            self.assertEqual(quality_report(database)["total_events"], 2)

    def test_batch_import_is_idempotent_and_exportable(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "events.jsonl"
            source.write_text(
                "\n".join(
                    [
                        json.dumps(
                            {
                                "event_id": "evt-1",
                                "recorded_at": "2026-01-01T10:00:00+00:00",
                                "emotion": "focused",
                                "intensity": 8,
                                "journal_text": "Built a pipeline",
                            }
                        ),
                        '{"emotion":"invalid","intensity":99,"journal_text":"bad"}',
                    ]
                ),
                encoding="utf-8",
            )
            database = root / "echo.db"
            first = import_jsonl(database, source)
            second = import_jsonl(database, source)
            self.assertEqual(first, {"received": 2, "inserted": 1, "invalid": 1, "duplicates": 0})
            self.assertEqual(second["duplicates"], 1)
            target = root / "export.jsonl"
            self.assertEqual(export_jsonl(database, target), 1)
            self.assertIn('"event_id": "evt-1"', target.read_text(encoding="utf-8"))

    def test_rejects_invalid_intensity(self) -> None:
        with self.assertRaises(ValueError):
            add_event(Path("unused.db"), "happy", 11, "Invalid")


if __name__ == "__main__":
    unittest.main()
