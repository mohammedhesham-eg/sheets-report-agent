# Google Sheets Report Agent

A Python agent that reads numbers from Google Sheets (or a local CSV when there is no connection),
writes a daily Arabic summary, flags anomalous values, and delivers the report to a file, Telegram or
email on a daily schedule.

- **No keys required.** With no configuration it reads `data/sample.csv` and writes the report to
  `output/`. Standard library only, Python 3.9+.
- **Anomaly detection.** For each metric the latest day is compared with history using a modified
  z-score over the median and MAD, with a configurable threshold and a minimum history.
- **Channels.** `CHANNELS=file,telegram,email`; the file copy is always written, and one failing
  channel does not stop the others (exit code 2 if any channel failed).
- **Retries and logging** with exponential backoff for both reads and sends.

```bash
PYTHONPATH=src python -m sheets_report_agent --once        # sample data
PYTHONPATH=src python -m sheets_report_agent --csv my.csv --once
PYTHONPATH=src python -m sheets_report_agent --schedule    # daily at SCHEDULE_TIME
python -m unittest discover -s tests -v
```

The Arabic README (`README.md`) is the original and documents the sheet format, the anomaly rules and
the channel settings.
