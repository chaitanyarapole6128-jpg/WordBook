"""Aggregation and threshold warnings."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta

import config as cfg


@dataclass
class Alert:
    level: str      # critical | warning | info
    code: str
    message: str


def generate_alerts(records, now: datetime | None = None) -> list:
    now = now or datetime.now()
    alerts: list = []
    total = len(records)
    if total == 0:
        return alerts

    ordered = sorted(records, key=lambda r: r.looked_up_at)
    failed = sum(1 for r in records if not r.found)
    if total >= cfg.MIN_LOOKUPS_FOR_RATES:
        rate = failed / total
        if rate >= cfg.NOT_FOUND_CRITICAL_RATE:
            alerts.append(Alert("critical", "not_found_rate",
                                f"{rate:.0%} of lookups found no entry. Check spelling or the data source."))
        elif rate >= cfg.NOT_FOUND_WARN_RATE:
            alerts.append(Alert("warning", "not_found_rate",
                                f"{rate:.0%} of lookups found no entry (limit {cfg.NOT_FOUND_WARN_RATE:.0%})."))

    streak = 0
    for r in reversed(ordered):
        if r.found:
            break
        streak += 1
    if streak >= cfg.CONSECUTIVE_FAILURES_WARN:
        alerts.append(Alert("warning", "failure_streak",
                            f"The last {streak} lookups in a row found no entry."))

    for word, n in Counter(r.word for r in records).most_common():
        if n >= cfg.REPEAT_LOOKUP_WARN:
            alerts.append(Alert("info", "repeat_lookup",
                                f"\"{word}\" has been looked up {n} times. It may be worth memorising."))
        else:
            break

    if total >= cfg.MIN_LOOKUPS_FOR_RATES:
        cache_share = sum(1 for r in records if r.source == "cache") / total
        if cache_share > cfg.CACHE_SHARE_WARN:
            alerts.append(Alert("warning", "cache_heavy",
                                f"{cache_share:.0%} of lookups came from the offline cache, so some definitions may be stale."))

    for r in records:
        if len(r.word) > cfg.LONG_WORD_ANOMALY:
            alerts.append(Alert("warning", "anomaly_long_word",
                                f"Unusual entry: \"{r.word}\" is {len(r.word)} letters long."))
        if r.found and not r.definition.strip():
            alerts.append(Alert("warning", "anomaly_no_definition",
                                f"\"{r.word}\" is marked found but has no definition."))

    last = ordered[-1].timestamp
    if now - last > timedelta(days=cfg.STALE_AFTER_DAYS):
        alerts.append(Alert("info", "stale", f"No lookups for {(now - last).days} days."))
    return alerts


def overall_status(alerts) -> str:
    if any(a.level == "critical" for a in alerts):
        return "critical"
    if any(a.level == "warning" for a in alerts):
        return "attention"
    return "healthy"


def compute_summary(records, now: datetime | None = None) -> dict:
    now = now or datetime.now()
    total = len(records)
    alerts = generate_alerts(records, now)
    base = {"total": total, "alerts": alerts, "status": overall_status(alerts)}
    if total == 0:
        return {**base, "unique_words": 0, "found": 0, "not_found": 0, "found_rate": 0.0,
                "avg_synonyms": 0.0, "avg_definition_words": 0.0, "by_category": {}, "by_source": {},
                "by_pos": {}, "top_words": [], "per_day": {}, "busiest_day": None, "trend": "flat",
                "last_7_days": 0, "previous_7_days": 0, "first_lookup": None, "last_lookup": None}

    found = [r for r in records if r.found]
    per_day = Counter(r.timestamp.date().isoformat() for r in records)
    cutoff7, cutoff14 = now - timedelta(days=7), now - timedelta(days=14)
    last7 = sum(1 for r in records if r.timestamp > cutoff7)
    prev7 = sum(1 for r in records if cutoff14 < r.timestamp <= cutoff7)
    trend = "up" if last7 > prev7 else "down" if last7 < prev7 else "flat"
    ordered = sorted(records, key=lambda r: r.looked_up_at)
    return {
        **base,
        "unique_words": len({r.word for r in records}),
        "found": len(found),
        "not_found": total - len(found),
        "found_rate": len(found) / total,
        "avg_synonyms": sum(len(r.synonyms) for r in found) / len(found) if found else 0.0,
        "avg_definition_words": (sum(len(r.definition.split()) for r in found) / len(found)) if found else 0.0,
        "by_category": dict(Counter(r.category for r in records).most_common()),
        "by_source": dict(Counter(r.source for r in records).most_common()),
        "by_pos": dict(Counter(r.part_of_speech for r in found if r.part_of_speech).most_common()),
        "top_words": Counter(r.word for r in records).most_common(10),
        "per_day": dict(sorted(per_day.items())),
        "busiest_day": max(per_day.items(), key=lambda kv: (kv[1], kv[0])),
        "trend": trend,
        "last_7_days": last7,
        "previous_7_days": prev7,
        "first_lookup": ordered[0].looked_up_at,
        "last_lookup": ordered[-1].looked_up_at,
    }
