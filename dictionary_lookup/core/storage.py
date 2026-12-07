"""Local JSON persistence with schema checks and corruption recovery."""
from __future__ import annotations

import json
import os
import shutil
from datetime import datetime
from pathlib import Path

from config import RECORDS_PATH, SAMPLE_PATH
from core.models import LookupRecord

SCHEMA_VERSION = 1


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def save_records(records, path=RECORDS_PATH) -> None:
    payload = {"schema_version": SCHEMA_VERSION, "records": [r.to_dict() for r in records]}
    _atomic_write(Path(path), json.dumps(payload, indent=2, ensure_ascii=False))


def load_records(path=RECORDS_PATH) -> tuple:
    """Return (records, notes). Never raises for missing or corrupt files."""
    path = Path(path)
    notes: list = []
    if not path.exists():
        save_records([], path)
        return [], ["No data file found, so a new empty one was created."]
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        items = raw.get("records") if isinstance(raw, dict) else raw
        if not isinstance(items, list):
            raise ValueError("records are not a list")
    except (OSError, UnicodeDecodeError, ValueError) as exc:   # JSONDecodeError is a ValueError
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = path.with_name(f"{path.name}.corrupt-{stamp}.bak")
        try:
            os.replace(path, backup)
            notes.append(f"The data file was unreadable ({exc}). It was moved to {backup.name} "
                         "and a clean file was created.")
        except OSError:
            notes.append(f"The data file was unreadable ({exc}); a clean file was created.")
        save_records([], path)
        return [], notes

    records = []
    for i, item in enumerate(items, 1):
        try:
            records.append(LookupRecord.from_dict(item))
        except ValueError as exc:
            notes.append(f"Skipped record {i}: {exc}")
    return records, notes


def add_record(record: LookupRecord, path=RECORDS_PATH) -> list:
    records, _ = load_records(path)
    records.append(record)
    save_records(records, path)
    return records


def add_records(new_records, path=RECORDS_PATH) -> list:
    records, _ = load_records(path)
    records.extend(new_records)
    save_records(records, path)
    return records


def reset_to_sample(path=RECORDS_PATH, sample=SAMPLE_PATH) -> list:
    if Path(sample).exists():
        shutil.copyfile(sample, path)
        return load_records(path)[0]
    save_records([], path)
    return []


def clear_records(path=RECORDS_PATH) -> None:
    save_records([], path)
