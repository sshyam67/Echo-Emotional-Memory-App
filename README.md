# Echo Emotional Memory App

A privacy-first local journaling data application that captures emotional
memories as structured events and stores them in SQLite.

## Why it belongs in a data-engineering portfolio

Echo demonstrates event modeling, input validation, durable storage,
aggregation, and privacy-aware design. It intentionally avoids claiming facial,
voice, encryption, or LLM features that are not implemented.

## Run

Add a journal event:

```bash
python echo.py add --emotion calm --intensity 7 --text "Finished a focused study session"
```

View an aggregate summary:

```bash
python echo.py summary
```

Use `--database path/to/echo.db` to select another local database.

```bash
python -m unittest discover -s tests -v
```

## Data model

Each event has an immutable ID, UTC timestamp, normalized emotion, intensity
from 1–10, and journal text. The summary query returns counts and average
intensity by emotion.

## Privacy and roadmap

Data stays local by default. Production work would add authenticated access,
encryption at rest, retention controls, consent-aware analytics, schema
migrations, and export/delete workflows.
