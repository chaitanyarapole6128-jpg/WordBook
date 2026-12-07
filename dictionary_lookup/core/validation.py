"""Defensive input validation shared by the CLI, GUI and importer."""
from __future__ import annotations

import re

MAX_WORD_LENGTH = 45          # longest English word in major dictionaries is 45 letters
MAX_CATEGORY_LENGTH = 30

# Letters (any language), optionally joined by single hyphens or apostrophes.
_WORD_RE = re.compile(r"^[^\W\d_]+(?:[-'][^\W\d_]+)*$")
_CATEGORY_RE = re.compile(r"^\w[\w \-]*$")


class ValidationError(ValueError):
    """Raised with a user-readable message when input is rejected."""


def clean_word(raw) -> str:
    if raw is None or not str(raw).strip():
        raise ValidationError("Enter a word to look up.")
    word = str(raw).strip().lower().replace("\u2019", "'")
    if re.search(r"\s", word):
        raise ValidationError("Look up one word at a time (no spaces).")
    if len(word) > MAX_WORD_LENGTH:
        raise ValidationError(f"That is longer than {MAX_WORD_LENGTH} characters, which no dictionary word reaches.")
    if re.search(r"\d", word):
        raise ValidationError("Words can't contain numbers.")
    if not _WORD_RE.match(word):
        raise ValidationError("Use letters only, with an optional hyphen or apostrophe inside the word.")
    return word


def clean_category(raw) -> str:
    if raw is None or not str(raw).strip():
        return "general"
    category = re.sub(r"\s+", " ", str(raw).strip().lower())
    if len(category) > MAX_CATEGORY_LENGTH:
        raise ValidationError(f"Category must be {MAX_CATEGORY_LENGTH} characters or fewer.")
    if not _CATEGORY_RE.match(category):
        raise ValidationError("Category can only contain letters, numbers, spaces and hyphens.")
    return category


def parse_synonyms(raw) -> list:
    if not raw:
        return []
    seen, out = set(), []
    for part in re.split(r"[;,|]", str(raw)):
        s = part.strip().lower()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def ask_validated(prompt: str, validator, input_fn=input, max_attempts=None):
    """Centralised input wrapper: loops until `validator` accepts the entry."""
    attempts = 0
    while True:
        try:
            return validator(input_fn(prompt))
        except ValidationError as exc:
            print(f"  ! {exc}")
        attempts += 1
        if max_attempts and attempts >= max_attempts:
            raise ValidationError("Too many invalid attempts.")
