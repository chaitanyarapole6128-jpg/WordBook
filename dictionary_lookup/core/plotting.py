"""Matplotlib charts. Figures are built without pyplot so they are safe in Streamlit."""
from __future__ import annotations

from datetime import date, timedelta

from matplotlib.figure import Figure

INK = "#1B2430"
BLUE = "#2B4C7E"
GOLD = "#E9B824"
GREY = "#9AA5B1"
PALETTE = [BLUE, GOLD, "#4F8A8B", "#B5533C", "#7A6C9B", GREY]


def _fig(title: str, size=(6.4, 3.4)):
    fig = Figure(figsize=size, dpi=110)
    ax = fig.add_subplot(111)
    ax.set_title(title, loc="left", fontsize=11, fontweight="bold", color=INK)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=INK, labelsize=8)
    return fig, ax


def _empty(fig, ax, text="No data yet"):
    ax.axis("off")
    ax.text(0.5, 0.5, text, ha="center", va="center", color=GREY, transform=ax.transAxes)
    return fig


def daily_trend(summary: dict) -> Figure:
    fig, ax = _fig("Lookups per day")
    per_day = summary.get("per_day") or {}
    if not per_day:
        return _empty(fig, ax)
    start, end = date.fromisoformat(min(per_day)), date.fromisoformat(max(per_day))
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    counts = [per_day.get(d.isoformat(), 0) for d in days]
    ax.plot(days, counts, color=BLUE, linewidth=1.8, marker="o", markersize=3)
    ax.fill_between(days, counts, color=BLUE, alpha=0.10)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("lookups", fontsize=8, color=INK)
    fig.autofmt_xdate(rotation=30)
    fig.tight_layout()
    return fig


def category_distribution(summary: dict) -> Figure:
    fig, ax = _fig("Lookups by category")
    data = summary.get("by_category") or {}
    if not data:
        return _empty(fig, ax)
    labels, values = list(data.keys())[::-1], list(data.values())[::-1]
    bars = ax.barh(labels, values, color=BLUE)
    ax.bar_label(bars, padding=3, fontsize=8, color=INK)
    ax.set_xlim(0, max(values) * 1.15)
    fig.tight_layout()
    return fig


def status_split(summary: dict) -> Figure:
    fig, ax = _fig("Found vs no entry", size=(4.2, 3.4))
    found, missing = summary.get("found", 0), summary.get("not_found", 0)
    if found + missing == 0:
        return _empty(fig, ax)
    ax.pie([found, missing], labels=["Found", "No entry"], colors=[BLUE, GOLD], startangle=90,
           counterclock=False, autopct=lambda p: f"{p:.0f}%" if p else "",
           wedgeprops={"width": 0.42, "edgecolor": "white"}, textprops={"fontsize": 8, "color": INK})
    fig.tight_layout()
    return fig


def top_words(summary: dict) -> Figure:
    fig, ax = _fig("Most looked-up words")
    data = summary.get("top_words") or []
    if not data:
        return _empty(fig, ax)
    words, counts = [w for w, _ in data][::-1], [c for _, c in data][::-1]
    bars = ax.barh(words, counts, color=GOLD)
    ax.bar_label(bars, padding=3, fontsize=8, color=INK)
    ax.set_xlim(0, max(counts) * 1.15)
    ax.xaxis.get_major_locator().set_params(integer=True)
    fig.tight_layout()
    return fig


def pos_distribution(summary: dict) -> Figure:
    fig, ax = _fig("Parts of speech")
    data = summary.get("by_pos") or {}
    if not data:
        return _empty(fig, ax)
    ax.bar(list(data.keys()), list(data.values()), color=[PALETTE[i % len(PALETTE)] for i in range(len(data))])
    fig.tight_layout()
    return fig


def all_charts(summary: dict) -> dict:
    return {
        "daily_trend": daily_trend(summary),
        "category_distribution": category_distribution(summary),
        "status_split": status_split(summary),
        "top_words": top_words(summary),
        "pos_distribution": pos_distribution(summary),
    }
