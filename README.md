# Echo Emotional Memory App

A privacy-first local event platform for ingesting, validating, storing, and
analyzing emotional journal data.

## Data architecture

```text
CLI events / JSONL batches
          |
          v
validation + normalization
          |
          v
idempotent SQLite event store
          |
          +--> quality report
          +--> aggregate analytics
          +--> portable JSONL export
```

## Data-engineering features

- Row-level validation and normalization
- Batch JSONL ingestion with duplicate protection
- Stable event IDs and source lineage
- Versioned SQLite schema with migration support
- Data-quality and source-distribution reporting
- Lossless JSONL export for portability
- Automated unit tests and GitHub Actions

## Run

```bash
python echo.py add --emotion calm --intensity 7 --text "Finished a focused study session"
python echo.py import data/sample_events.jsonl
python echo.py summary
python echo.py quality
python echo.py export output/events.jsonl
```

Use `--database path/to/echo.db` before the command to select another database.

```bash
python -m unittest discover -s tests -v
```

## Event contract

| Field | Rule |
|---|---|
| `event_id` | Stable unique identifier; generated when omitted |
| `recorded_at` | ISO-8601 timestamp; UTC generated when omitted |
| `emotion` | Required and normalized to lowercase |
| `intensity` | Integer from 1 through 10 |
| `journal_text` | Required non-empty text |
| `source` | Automatically records CLI or batch origin |

## Privacy and honest scope

Data stays local by default. Echo does not claim face, voice, LLM, or encryption
features that are not implemented. Production evolution would add authenticated
access, encryption at rest, retention policies, consent-aware analytics,
orchestration, and governed delete workflows.
