#!/usr/bin/env python3
"""Turnover of the upcoming-launch list between weekly snapshots.

For each consecutive pair of data/upcoming_*.csv snapshots, every launch that
was still upcoming in the earlier snapshot is followed into the later one:

- stayed: still listed in the later snapshot
- left_due: gone, and its earlier NET was timed and fell before the later
  snapshot date (most likely flew)
- left_not_due: gone, but its earlier NET was still in the future (removed,
  postponed past the list, or otherwise dropped)
- left_placeholder: gone, and its earlier NET was only a day/month/year
  placeholder, so "due" cannot be judged

Each snapshot holds at most 50 launches (limit=50), so a far-future launch can
also leave the list simply because nearer launches were added.

A launch that left and shows up again in a later snapshot is flagged
``returned_later``: it was dropped from the list, not flown or cancelled.

Writes data/turnover.csv (one row per snapshot pair), data/turnover_left.csv
(every launch that left, with its class) and turnover.png. Local snapshots only;
no API calls.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from launch_slip import annotate_precision

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DONE = {"Success", "Failure", "Partial Failure"}
CLASSES = ["left_due", "left_not_due", "left_placeholder"]


def _upcoming(df: pd.DataFrame) -> pd.DataFrame:
    if "status" in df:
        return df[~df["status"].isin(DONE)].copy()
    return df.copy()


def classify_left(prev: pd.DataFrame, later: pd.DataFrame, later_date: str) -> pd.DataFrame:
    """Launches upcoming in prev but absent from later, with a 'left_class'."""
    prev_up = annotate_precision(_upcoming(prev))
    gone = prev_up[~prev_up["id"].isin(set(later["id"]))].copy()
    cutoff = pd.Timestamp(later_date, tz="UTC")
    net = pd.to_datetime(gone["net"], utc=True, errors="coerce")
    classes = []
    for cls, n in zip(gone["precision"], net):
        if cls != "timed" or pd.isna(n):
            classes.append("left_placeholder")
        elif n < cutoff:
            classes.append("left_due")
        else:
            classes.append("left_not_due")
    gone["left_class"] = classes
    return gone


def pair_turnover(prev: pd.DataFrame, later: pd.DataFrame, later_date: str) -> dict:
    prev_up = _upcoming(prev)
    gone = classify_left(prev, later, later_date)
    row = {
        "upcoming_before": int(len(prev_up)),
        "stayed": int(len(prev_up) - len(gone)),
        "left": int(len(gone)),
    }
    for c in CLASSES:
        row[c] = int((gone["left_class"] == c).sum())
    row["new_in_list"] = int((~later["id"].isin(set(prev["id"]))).sum())
    return row


def main() -> int:
    files = sorted(DATA.glob("upcoming_*.csv"))
    if len(files) < 2:
        print("Need at least two snapshots.")
        return 1
    rows, left_rows = [], []
    ids_by_date = {f.stem[9:]: set(pd.read_csv(f)["id"]) for f in files}
    for fa, fb in zip(files, files[1:]):
        a, b = pd.read_csv(fa), pd.read_csv(fb)
        rows.append({"from": fa.stem[9:], "to": fb.stem[9:], **pair_turnover(a, b, fb.stem[9:])})
        gone = classify_left(a, b, fb.stem[9:])
        for _, r in gone.iterrows():
            left_rows.append({"from": fa.stem[9:], "to": fb.stem[9:], "id": r["id"], "name": r["name"],
                              "net_before": r["net"], "status_before": r.get("status", ""),
                              "precision_before": r["precision"], "left_class": r["left_class"],
                              "returned_later": any(r["id"] in ids_by_date[d] for d in ids_by_date if d > fb.stem[9:])})
    df = pd.DataFrame(rows)
    df.to_csv(DATA / "turnover.csv", index=False)
    left = pd.DataFrame(left_rows)
    left.to_csv(DATA / "turnover_left.csv", index=False)
    print(df.to_string(index=False))
    print("Totals:", {c: int(df[c].sum()) for c in CLASSES})
    ret = left[left["returned_later"]]
    print(f"Left and later returned to the list: {len(ret)}")
    if len(ret):
        print(ret[["from", "to", "name", "net_before", "left_class"]].to_string(index=False))

    fig, ax = plt.subplots(figsize=(8, 4.4))
    bottom = pd.Series(0, index=df.index, dtype=float)
    colors = {"left_due": "#2e7d32", "left_not_due": "#ef6c00", "left_placeholder": "#9e9e9e"}
    labels = {"left_due": "left, timed NET already due (likely flew)",
              "left_not_due": "left, timed NET still ahead",
              "left_placeholder": "left, placeholder NET"}
    for c in CLASSES:
        ax.bar(df["to"], df[c], bottom=bottom, color=colors[c], label=labels[c])
        bottom = bottom + df[c]
    ax.set_ylabel("Launches gone from the list")
    ax.set_xlabel("Later snapshot")
    ax.set_title("Upcoming-launch list turnover between weekly snapshots")
    ax.legend(fontsize=8)
    fig.autofmt_xdate()
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.text(0.5, 0.01, "Each snapshot is the next 50 launches from Launch Library 2; far-future rows can drop off when nearer ones are added.",
             ha="center", fontsize=8, color="0.35")
    fig.savefig(ROOT / "turnover.png", dpi=120)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
