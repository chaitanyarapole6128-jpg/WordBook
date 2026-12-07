"""Central paths and tunable settings."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DICT_TOOL_DATA", BASE_DIR / "data"))
REPORTS_DIR = BASE_DIR / "reports"

RECORDS_PATH = DATA_DIR / "lookups.json"          # live history (persisted)
SAMPLE_PATH = DATA_DIR / "sample_lookups.json"    # pristine demo dataset
CACHE_PATH = DATA_DIR / "mock_cache.json"         # offline definitions cache

API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
API_TIMEOUT_SECONDS = 6

DEFAULT_CATEGORIES = ["general", "academic", "work", "science", "literature", "daily life"]

# Threshold warning settings (see core/summary.py)
NOT_FOUND_WARN_RATE = 0.25
NOT_FOUND_CRITICAL_RATE = 0.50
MIN_LOOKUPS_FOR_RATES = 8
CONSECUTIVE_FAILURES_WARN = 3
REPEAT_LOOKUP_WARN = 4
STALE_AFTER_DAYS = 7
CACHE_SHARE_WARN = 0.50
LONG_WORD_ANOMALY = 30
