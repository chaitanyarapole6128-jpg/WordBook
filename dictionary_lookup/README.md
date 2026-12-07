# Wordbook: Dictionary Lookup Tool (DataSpark Challenge #114)

Look up word meanings through a dictionary API, save every lookup locally, search your history,
and get summaries, charts and exports. Works offline through a local cache when the network or API fails.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py          # GUI
python cli.py                 # terminal menu (standard library + matplotlib only)
python -m unittest discover -s tests -v
```

Python 3.10+. The lookup API is [dictionaryapi.dev](https://dictionaryapi.dev) (free, no key).

## Features

| Brief requirement | Where |
|---|---|
| Interactive terminal menu | `cli.py` |
| Defensive input validation | `core/validation.py` (used by CLI, GUI and importer) |
| Core logic: API lookup + fallback | `core/api_client.py` |
| Local JSON persistence, corruption recovery | `core/storage.py` |
| Keyword and category search | `core/search.py`, History tab |
| Executive summary | `core/summary.py`, Analytics tab |
| Matplotlib charts | `core/plotting.py` |
| Markdown / TXT audit / CSV export (stretch) | `core/export.py`, Export tab |
| Threshold warnings (stretch) | `core/summary.py`: failure rate, streaks, repeats, stale, anomalies |
| GUI (stretch) | `app.py` (Streamlit) |
| Bulk CSV import with row error log (stretch) | `core/importer.py`, Import tab |

Alert thresholds live in `config.py`.

## Data

- `data/lookups.json`: live history. Created automatically if missing; a corrupted file is moved to `*.corrupt-*.bak` and replaced.
- `data/sample_lookups.json` / `.csv`: 49 demo entries (found, not found, repeats, hyphen/apostrophe words, a 34-letter word, an entry with no example).
- `data/mock_cache.json`: 40 words served when offline. Successful online lookups are added to it.
- `data/sample_import.csv`: 12 rows with deliberate errors (blank word, digits, spaces, bad date, duplicate, missing definition, 50-letter word).
- `python tools/build_sample_data.py` regenerates all of the above (this resets `lookups.json`).

## Demo script (about 3 minutes)

1. Launch `streamlit run app.py`. Show the sample history already loaded.
2. **Look up** tab: enter `abc123`, then `two words`, then blank. Each is rejected with a clear message. Then look up `ephemeral`.
3. Turn on **Offline mode** in the sidebar and look up `serendipity` to show the cache fallback.
4. **History** tab: search `fruit`-style keywords, filter by category, sort, paginate.
5. **Analytics** tab: metrics, alerts (repeat lookups, 34-letter anomaly), five charts.
6. **Import** tab: upload `data/sample_import.csv`, show the row-by-row error table, download the error log, add the valid rows.
7. Stop the app, relaunch it: the history (including your new entries) is still there.
8. **Export** tab: download the Markdown report, or save the full bundle (with chart PNGs) to `reports/`.
