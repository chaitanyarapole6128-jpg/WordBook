"""Markdown, plain-text audit log and CSV exports."""
from __future__ import annotations

import csv
import io
from datetime import datetime
from pathlib import Path

from core import plotting

CSV_FIELDS = ["word", "category", "status", "part_of_speech", "definition", "example",
              "phonetic", "synonyms", "source", "looked_up_at"]


def records_to_csv(records) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=CSV_FIELDS)
    writer.writeheader()
    for r in records:
        row = r.to_dict()
        row["synonyms"] = "; ".join(r.synonyms)
        writer.writerow({k: row[k] for k in CSV_FIELDS})
    return buf.getvalue()


def summary_to_csv(summary: dict) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["metric", "value"])
    for key in ("total", "unique_words", "found", "not_found"):
        writer.writerow([key, summary[key]])
    writer.writerow(["found_rate", f"{summary['found_rate']:.3f}"])
    writer.writerow(["avg_synonyms", f"{summary['avg_synonyms']:.2f}"])
    writer.writerow(["avg_definition_words", f"{summary['avg_definition_words']:.1f}"])
    writer.writerow(["status", summary["status"]])
    for name, value in summary["by_category"].items():
        writer.writerow([f"category:{name}", value])
    for name, value in summary["by_source"].items():
        writer.writerow([f"source:{name}", value])
    return buf.getvalue()


def build_markdown(records, summary: dict) -> str:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"# Dictionary lookup report", f"_Generated {stamp}_", "", "## Summary", ""]
    lines += [
        f"- Total lookups: **{summary['total']}** ({summary['unique_words']} unique words)",
        f"- Found: **{summary['found']}**, no entry: **{summary['not_found']}** "
        f"({summary['found_rate']:.0%} found)",
        f"- Average synonyms per found word: {summary['avg_synonyms']:.1f}",
        f"- Average definition length: {summary['avg_definition_words']:.1f} words",
        f"- Last 7 days: {summary['last_7_days']} lookups (previous 7 days: {summary['previous_7_days']}, trend {summary['trend']})",
        f"- Overall status: **{summary['status']}**",
        "",
    ]
    if summary["busiest_day"]:
        lines.append(f"Busiest day: {summary['busiest_day'][0]} with {summary['busiest_day'][1]} lookups.\n")
    lines += ["## Alerts", ""]
    lines += [f"- **{a.level}**: {a.message}" for a in summary["alerts"]] or ["- None"]
    lines += ["", "## By category", "", "| Category | Lookups |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in summary["by_category"].items()]
    lines += ["", "## Most looked-up words", "", "| Word | Lookups |", "|---|---|"]
    lines += [f"| {w} | {n} |" for w, n in summary["top_words"]]
    lines += ["", "## Recent lookups", "", "| When | Word | Category | Status | Definition |", "|---|---|---|---|---|"]
    for r in sorted(records, key=lambda r: r.looked_up_at, reverse=True)[:20]:
        definition = (r.definition[:70] + "...") if len(r.definition) > 70 else r.definition
        lines.append(f"| {r.looked_up_at.replace('T', ' ')} | {r.word} | {r.category} | {r.status} | {definition.replace('|', '/')} |")
    return "\n".join(lines) + "\n"


def build_audit_log(records, summary: dict) -> str:
    lines = [
        "DICTIONARY LOOKUP AUDIT LOG",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        f"Records: {len(records)}   Status: {summary['status']}",
        "-" * 78,
    ]
    for a in summary["alerts"]:
        lines.append(f"[{a.level.upper():8}] {a.message}")
    if summary["alerts"]:
        lines.append("-" * 78)
    for r in sorted(records, key=lambda r: r.looked_up_at):
        lines.append(f"{r.looked_up_at}  {r.word:<22} {r.category:<12} {r.status:<10} {r.source}")
    return "\n".join(lines) + "\n"


def write_report_bundle(records, summary: dict, outdir) -> list:
    """Write markdown, audit log, CSVs and chart PNGs. Returns the created paths."""
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    files = {
        f"report-{stamp}.md": build_markdown(records, summary),
        f"audit-{stamp}.txt": build_audit_log(records, summary),
        f"lookups-{stamp}.csv": records_to_csv(records),
        f"summary-{stamp}.csv": summary_to_csv(summary),
    }
    paths = []
    for name, text in files.items():
        path = outdir / name
        path.write_text(text, encoding="utf-8")
        paths.append(path)
    for name, fig in plotting.all_charts(summary).items():
        path = outdir / f"chart-{name}-{stamp}.png"
        fig.savefig(path, bbox_inches="tight")
        paths.append(path)
    return paths
