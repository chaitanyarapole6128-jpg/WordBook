"""Menu-driven terminal interface. Run: python cli.py"""
from __future__ import annotations

import sys
from pathlib import Path

import config as cfg
from core import export, plotting, search
from core.api_client import STATUS_UNAVAILABLE, lookup_word
from core.importer import ImportFormatError, import_csv
from core.models import STATUS_FOUND
from core.storage import add_record, add_records, load_records
from core.summary import compute_summary
from core.validation import ValidationError, ask_validated, clean_category, clean_word

RESET, BOLD, DIM = "\033[0m", "\033[1m", "\033[2m"
GOLD, BLUE, RED, GREEN = "\033[33m", "\033[34m", "\033[31m", "\033[32m"
if not sys.stdout.isatty():
    RESET = BOLD = DIM = GOLD = BLUE = RED = GREEN = ""

BANNER = f"""{BOLD}{BLUE}
 ┌──────────────────────────────────────────┐
 │  WORDBOOK  ·  Dictionary Lookup Tool     │
 │  Look up. Save. Review. Learn.           │
 └──────────────────────────────────────────┘{RESET}"""

MENU = """
  1  Look up a word
  2  Browse history
  3  Search history
  4  Summary and alerts
  5  Save charts (PNG)
  6  Export reports
  7  Import CSV
  8  Toggle offline mode  ({mode})
  0  Quit
"""


def table(records, page_size=10):
    """Fixed-width table with pagination."""
    if not records:
        print(f"  {DIM}Nothing to show.{RESET}")
        return
    page = 1
    while True:
        items, pages, page = search.paginate(records, page, page_size)
        print(f"\n  {BOLD}{'WHEN':<17}{'WORD':<18}{'CATEGORY':<12}{'STATUS':<11}{'SRC':<7}{RESET}")
        print("  " + "-" * 64)
        for r in items:
            word = r.word if len(r.word) <= 16 else r.word[:15] + "…"
            colour = GREEN if r.found else RED
            print(f"  {r.looked_up_at[:16].replace('T', ' '):<17}{word:<18}{r.category[:11]:<12}"
                  f"{colour}{r.status:<11}{RESET}{r.source:<7}")
        print(f"  {DIM}page {page}/{pages} · {len(records)} records{RESET}")
        if pages == 1:
            return
        choice = input("  [n]ext, [p]revious, or Enter to stop: ").strip().lower()
        if choice == "n":
            page = min(page + 1, pages)
        elif choice == "p":
            page = max(page - 1, 1)
        else:
            return


def show_result(res):
    if res.status == STATUS_UNAVAILABLE:
        print(f"  {RED}{res.message}{RESET}")
        return
    if res.status != STATUS_FOUND:
        print(f"  {RED}{res.message}{RESET}")
        return
    print(f"\n  {BOLD}{GOLD}{res.word}{RESET} {DIM}{res.phonetic}{RESET}  [{res.source}]")
    if res.message:
        print(f"  {DIM}{res.message}{RESET}")
    for i, m in enumerate(res.meanings, 1):
        print(f"  {i}. ({m['part_of_speech']}) {m['definition']}")
        if m.get("example"):
            print(f"     {DIM}e.g. {m['example']}{RESET}")
    syn = sorted({s for m in res.meanings for s in m.get("synonyms", [])})
    if syn:
        print(f"  {DIM}Synonyms: {', '.join(syn)}{RESET}")


def do_lookup(state):
    word = ask_validated("  Word: ", clean_word)
    category = ask_validated("  Category (Enter for 'general'): ", clean_category)
    res = lookup_word(word, offline=state["offline"])
    show_result(res)
    if res.status != STATUS_UNAVAILABLE:
        add_record(res.to_record(category), state["path"])
        print(f"  {GREEN}Saved to history.{RESET}")


def do_search(state):
    records, _ = load_records(state["path"])
    keyword = input("  Keyword (blank = any): ").strip()
    cats = input(f"  Category (blank = any; have: {', '.join(search.categories_in(records))}): ").strip().lower()
    status = input("  Status [found/not_found] (blank = any): ").strip().lower() or None
    if status not in (None, "found", "not_found"):
        print(f"  {RED}Status must be 'found' or 'not_found'.{RESET}")
        return
    hits = search.filter_records(records, keyword, [cats] if cats else None, status)
    table(search.sort_records(hits))


def do_summary(state):
    records, _ = load_records(state["path"])
    s = compute_summary(records)
    colour = {"healthy": GREEN, "attention": GOLD, "critical": RED}[s["status"]]
    print(f"\n  {BOLD}Summary{RESET}  status: {colour}{s['status']}{RESET}")
    print(f"  Total lookups     {s['total']} ({s['unique_words']} unique words)")
    print(f"  Found / no entry  {s['found']} / {s['not_found']}  ({s['found_rate']:.0%} found)")
    print(f"  Avg synonyms      {s['avg_synonyms']:.1f}")
    print(f"  Avg definition    {s['avg_definition_words']:.1f} words")
    print(f"  Last 7 days       {s['last_7_days']}  (previous 7: {s['previous_7_days']}, trend {s['trend']})")
    if s["busiest_day"]:
        print(f"  Busiest day       {s['busiest_day'][0]} ({s['busiest_day'][1]} lookups)")
    print(f"\n  {BOLD}By category{RESET}")
    for name, n in s["by_category"].items():
        print(f"  {name:<14}{'█' * n} {n}")
    print(f"\n  {BOLD}Top words{RESET}")
    for w, n in s["top_words"][:5]:
        print(f"  {w:<18}{n}")
    for a in s["alerts"]:
        colour = {"critical": RED, "warning": GOLD, "info": BLUE}[a.level]
        print(f"  {colour}[{a.level.upper()}]{RESET} {a.message}")


def do_charts(state):
    records, _ = load_records(state["path"])
    s = compute_summary(records)
    cfg.REPORTS_DIR.mkdir(exist_ok=True)
    for name, fig in plotting.all_charts(s).items():
        path = cfg.REPORTS_DIR / f"chart-{name}.png"
        fig.savefig(path, bbox_inches="tight")
        print(f"  Saved {path}")


def do_export(state):
    records, _ = load_records(state["path"])
    paths = export.write_report_bundle(records, compute_summary(records), cfg.REPORTS_DIR)
    for p in paths:
        print(f"  Saved {p}")


def do_import(state):
    raw = input("  Path to CSV file: ").strip().strip('"')
    path = Path(raw)
    if not path.is_file():
        print(f"  {RED}File not found: {raw}{RESET}")
        return
    enrich = input("  Fill empty definitions by lookup? [y/N]: ").strip().lower() == "y"
    existing, _ = load_records(state["path"])
    try:
        result = import_csv(path.read_bytes(), existing, enrich=enrich, offline=state["offline"])
    except ImportFormatError as exc:
        print(f"  {RED}{exc}{RESET}")
        return
    add_records(result.records, state["path"])
    print(f"  {GREEN}Imported {len(result.records)} of {result.total_rows} rows.{RESET}")
    for e in result.errors:
        print(f"  {RED}row {e.row}{RESET} '{e.word[:20]}': {e.reason}")
    if result.errors:
        log = cfg.REPORTS_DIR / "import-errors.csv"
        cfg.REPORTS_DIR.mkdir(exist_ok=True)
        log.write_text(result.error_log_csv(), encoding="utf-8")
        print(f"  Error log saved to {log}")


def main():
    state = {"offline": False, "path": cfg.RECORDS_PATH}
    records, notes = load_records(state["path"])
    print(BANNER)
    for n in notes:
        print(f"  {GOLD}{n}{RESET}")
    print(f"  {len(records)} saved lookups loaded.")
    actions = {"1": do_lookup, "3": do_search, "4": do_summary, "5": do_charts,
               "6": do_export, "7": do_import}
    while True:
        print(MENU.format(mode="ON" if state["offline"] else "OFF"))
        try:
            choice = input("  Choose: ").strip()
            if choice == "0":
                print("  Goodbye.")
                return
            if choice == "2":
                table(search.sort_records(load_records(state["path"])[0]))
            elif choice == "8":
                state["offline"] = not state["offline"]
                print(f"  Offline mode {'on' if state['offline'] else 'off'}.")
            elif choice in actions:
                actions[choice](state)
            else:
                print(f"  {RED}Pick a number from the menu.{RESET}")
        except (KeyboardInterrupt, EOFError):
            print("\n  Goodbye.")
            return


if __name__ == "__main__":
    main()
