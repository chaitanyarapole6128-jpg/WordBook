"""Bulk CSV import with automatic format validation and a row-by-row error log."""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import datetime

from core.api_client import STATUS_UNAVAILABLE, lookup_word
from core.models import STATUS_FOUND, LookupRecord
from core.validation import ValidationError, clean_category, clean_word, parse_synonyms

MAX_ROWS = 5000
REQUIRED_COLUMNS = {"word"}
KNOWN_COLUMNS = {"word", "category", "part_of_speech", "definition", "example",
                 "synonyms", "phonetic", "looked_up_at"}


class ImportFormatError(ValueError):
    """The file as a whole can't be used (not CSV, no 'word' column, too large)."""


@dataclass
class RowError:
    row: int
    word: str
    reason: str


@dataclass
class ImportResult:
    total_rows: int = 0
    records: list = field(default_factory=list)
    errors: list = field(default_factory=list)

    def error_log_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["row", "word", "reason"])
        for e in self.errors:
            writer.writerow([e.row, e.word, e.reason])
        return buf.getvalue()


def import_csv(text, existing=None, enrich: bool = False, offline: bool = True,
               cache_path=None, fetcher=None) -> ImportResult:
    """Validate every row. Good rows become records; bad rows are logged with a reason."""
    if isinstance(text, bytes):
        try:
            text = text.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ImportFormatError("The file isn't UTF-8 text. Save it as CSV (UTF-8) and try again.") from None
    text = text.lstrip("\ufeff")
    if not text.strip():
        raise ImportFormatError("The file is empty.")

    reader = csv.DictReader(io.StringIO(text))
    headers = {(h or "").strip().lower() for h in (reader.fieldnames or [])}
    if not REQUIRED_COLUMNS <= headers:
        raise ImportFormatError("Missing required column 'word'. "
                                f"Found columns: {', '.join(sorted(h for h in headers if h)) or 'none'}.")

    seen = {(r.word, r.looked_up_at) for r in (existing or [])}
    result = ImportResult()
    lookup_kwargs = {}
    if cache_path is not None:
        lookup_kwargs["cache_path"] = cache_path
    if fetcher is not None:
        lookup_kwargs["fetcher"] = fetcher

    for row_no, raw in enumerate(reader, start=2):      # row 1 is the header
        if result.total_rows >= MAX_ROWS:
            raise ImportFormatError(f"Too many rows (limit {MAX_ROWS}). Split the file and import in parts.")
        result.total_rows += 1
        row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw.items() if k}
        word_raw = row.get("word", "")
        try:
            word = clean_word(word_raw)
            category = clean_category(row.get("category"))
            stamp = row.get("looked_up_at") or datetime.now().isoformat(timespec="seconds")
            try:
                datetime.fromisoformat(stamp)
            except ValueError:
                raise ValidationError(f"Date '{stamp}' isn't in YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS format.") from None

            definition = row.get("definition", "")
            if definition:
                rec = LookupRecord(word=word, category=category, status=STATUS_FOUND,
                                   part_of_speech=row.get("part_of_speech", "").lower(),
                                   definition=definition, example=row.get("example", ""),
                                   phonetic=row.get("phonetic", ""),
                                   synonyms=parse_synonyms(row.get("synonyms")),
                                   source="import", looked_up_at=stamp)
            elif enrich:
                res = lookup_word(word, offline=offline, **lookup_kwargs)
                if res.status == STATUS_UNAVAILABLE:
                    raise ValidationError("No definition in the file and the lookup service/cache has none either.")
                rec = res.to_record(category)
                rec.looked_up_at = stamp
            else:
                raise ValidationError("Definition is empty. Fill it in, or import with lookup enabled.")

            key = (rec.word, rec.looked_up_at)
            if key in seen:
                raise ValidationError("Duplicate of an existing entry (same word and time).")
            seen.add(key)
            result.records.append(rec)
        except ValidationError as exc:
            result.errors.append(RowError(row_no, word_raw, str(exc)))
    return result
