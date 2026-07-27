import tempfile
import unittest
from pathlib import Path

from echo import add_event, summarize


class EchoTests(unittest.TestCase):
    def test_adds_and_summarizes_events(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "echo.db"
            add_event(database, "Calm", 6, "A productive morning")
            add_event(database, "calm", 8, "Finished a project")
            self.assertEqual(summarize(database), [("calm", 2, 7.0)])

    def test_rejects_invalid_intensity(self) -> None:
        with self.assertRaises(ValueError):
            add_event(Path("unused.db"), "happy", 11, "Invalid")


if __name__ == "__main__":
    unittest.main()
