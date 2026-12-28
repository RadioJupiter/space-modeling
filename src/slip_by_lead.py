#!/usr/bin/env python3
"""Do timed NETs slip more when launch day is close?

For every consecutive pair of data/upcoming_*.csv snapshots, keep comparisons
where both NETs are timed (hour precision or better). Lead time is the days
from the earlier snapshot date (00:00 UTC) to that snapshot's NET.

Buckets match precision_by_lead.py: 0-7 d, 7-14 d, 14-30 d, 30+ d.
A slip is a later move of at least 1 hour. Placeholder dates are excluded.

Writes data/slip_by_lead.csv (one row per lead-time bucket, pooled across
pairs) and slip_by_lead.png. Local snapshots only; no API calls.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from launch_slip import FLAG_OK, MIN_SLIP_DAYS, compare_frames_all

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BUCKETS = [(0, 7, "0-7 d"), (7, 14, "7-14 d"), (14, 30, "14-30 d"), (30, 10_000, "30+ d")]


def bucket(lead_days: float) -> str | None:
    """Lead-time bucket. A NET already past the snapshot date counts as 0-7 d."""
    if pd.isna(lead_days):
        return None
    if lead_days < 0:
        return "0-7 d"
    for lo, hi, label in BUCKETS:
        if lo <= lead_days < hi:
            return label
    return None


def timed_with_lead(a: pd.DataFrame, b: pd.DataFrame, earlier_date: str) -> pd.DataFrame:
    """Timed comparisons for one pair, with lead_days and bucket."""
    rows = compare_frames_all(a, b)
    timed = rows[rows["precision_flag"] == FLAG_OK].copy()
    if timed.empty:
        timed["lead_days"] = pd.Series(dtype=float)
        timed["bucket"] = pd.Series(dtype=str)
        timed["slipped"] = pd.Series(dtype=bool)
        return timed
    snap = pd.Timestamp(earlier_date, tz="UTC")
    net_a = pd.to_datetime(timed["net_a"], utc=True, errors="coerce")
    timed["lead_days"] = (net_a - snap).dt.total_seconds() / 86400.0
    timed["bucket"] = [bucket(x) for x in timed["lead_days"]]
    timed["slipped"] = timed["slip_days"] >= MIN_SLIP_DAYS
    return timed


def summarize(timed: pd.DataFrame) -> pd.DataFrame:
    """One row per lead-time bucket."""
    labels = [b[2] for b in BUCKETS]
    out = []
    for label in labels:
        sub = timed[timed["bucket"] == label] if len(timed) else timed
        n = int(len(sub))
        slipped = int(sub["slipped"].sum()) if n else 0
        slip = sub["slip_days"] if n else pd.Series(dtype=float)
        def _r(v: float) -> float:
            x = round(float(v), 3)
            return 0.0 if x == 0 else x
        out.append({
            "bucket": label,
            "timed": n,
            "slipped": slipped,
            "share_slipped": _r(slipped / n) if n else 0.0,
            "mean_slip_days": _r(slip.mean()) if n else 0.0,
            "median_slip_days": _r(slip.median()) if n else 0.0,
            "max_slip_days": _r(slip.max()) if n else 0.0,
        })
    return pd.DataFrame(out)


def collect(files: list[Path]) -> pd.DataFrame:
    parts = []
    for fa, fb in zip(files, files[1:]):
        part = timed_with_lead(pd.read_csv(fa), pd.read_csv(fb), fa.stem[9:])
        if len(part):
            part = part.copy()
            part["from"] = fa.stem[9:]
            part["to"] = fb.stem[9:]
            parts.append(part)
    if not parts:
        return pd.DataFrame()
    return pd.concat(parts, ignore_index=True)


def main() -> int:
    files = sorted(DATA.glob("upcoming_*.csv"))
    if len(files) < 2:
        print("Need at least two snapshots.")
        return 1
    timed = collect(files)
    summary = summarize(timed)
    summary.to_csv(DATA / "slip_by_lead.csv", index=False, float_format="%.3f")
    print(f"{len(files)} snapshots, {len(timed)} timed comparisons")
    print(summary.to_string(index=False))

    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    x = range(len(summary))
    ax.bar(list(x), summary["share_slipped"], color="#c0392b", label="share that slipped")
    ax.set_xticks(list(x))
    ax.set_xticklabels(summary["bucket"])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Share of timed comparisons that slipped")
    ax.set_xlabel("Lead time from earlier snapshot to earlier NET")
    ax.set_title("Timed NET slips by lead time")
    for i, row in summary.iterrows():
        ax.text(i, row["share_slipped"] + 0.03, f"{int(row['slipped'])}/{int(row['timed'])}",
                ha="center", va="bottom", fontsize=9)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    fig.text(
        0.5, 0.015,
        "Timed NETs only (hour or better); slip = move later ≥ 1 h. Lead time is measured on the earlier snapshot.",
        ha="center", va="bottom", fontsize=8, color="0.35",
    )
    fig.savefig(ROOT / "slip_by_lead.png", dpi=120)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
