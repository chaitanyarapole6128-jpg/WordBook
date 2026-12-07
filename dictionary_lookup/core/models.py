"""Data structures for stored lookups."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime

STATUS_FOUND = "found"
STATUS_NOT_FOUND = "not_found"
VALID_STATUSES = (STATUS_FOUND, STATUS_NOT_FOUND)
VALID_SOURCES = ("api", "cache", "import")


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


@dataclass
class LookupRecord:
    word: str
    category: str = "general"
    status: str = STATUS_FOUND
    part_of_speech: str = ""
    definition: str = ""
    example: str = ""
    phonetic: str = ""
    synonyms: list = field(default_factory=list)
    source: str = "api"
    looked_up_at: str = field(default_factory=now_iso)

    @property
    def timestamp(self) -> datetime:
        return datetime.fromisoformat(self.looked_up_at)

    @property
    def found(self) -> bool:
        return self.status == STATUS_FOUND

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "LookupRecord":
        """Build a record from untrusted data; raises ValueError if unusable."""
        if not isinstance(data, dict):
            raise ValueError("record is not an object")
        word = data.get("word")
        if not isinstance(word, str) or not word.strip():
            raise ValueError("missing 'word'")
        status = data.get("status", STATUS_FOUND)
        if status not in VALID_STATUSES:
            raise ValueError(f"unknown status {status!r}")
        synonyms = data.get("synonyms", [])
        if isinstance(synonyms, str):
            synonyms = [s.strip() for s in synonyms.replace(",", ";").split(";") if s.strip()]
        if not isinstance(synonyms, list):
            raise ValueError("'synonyms' must be a list")
        stamp = data.get("looked_up_at") or now_iso()
        try:
            datetime.fromisoformat(str(stamp))
        except ValueError:
            raise ValueError(f"bad timestamp {stamp!r}") from None
        return cls(
            word=word.strip().lower(),
            category=str(data.get("category") or "general"),
            status=status,
            part_of_speech=str(data.get("part_of_speech") or ""),
            definition=str(data.get("definition") or ""),
            example=str(data.get("example") or ""),
            phonetic=str(data.get("phonetic") or ""),
            synonyms=[str(s) for s in synonyms],
            source=str(data.get("source") or "api"),
            looked_up_at=str(stamp),
        )
