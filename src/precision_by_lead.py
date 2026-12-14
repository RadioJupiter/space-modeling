#!/usr/bin/env python3
"""How precise are upcoming NETs as launch day approaches?

For every snapshot, classify each still-upcoming launch as timed / day / coarse
(see precision.py) and bucket by lead time (days from snapshot date to NET).
Writes data/precision_by_lead.csv and precision_by_lead.png. Real LL2 snapshots only.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from precision import COARSE, DAY, TIMED, resolve_class

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
BUCKETS = [(0, 7, "0-7 d"), (7, 14, "7-14 d"), (14, 30, "14-30 d"), (30, 10_000, "30+ d")]
DONE = {"Success", "Failure", "Partial Failure"}


def bucket(lead_days: float) -> str | None:
    for lo, hi, label in BUCKETS:
        if lo <= lead_days < hi:
            return label
    return None


def classify(df: pd.DataFrame, snap_date: str) -> pd.DataFrame:
    """Return rows with 'class' and 'bucket' for launches not yet flown."""
    df = df[~df.get("status", pd.Series(dtype=str)).isin(DONE)].copy() if "status" in df else df.copy()
    net = pd.to_datetime(df["net"], utc=True, errors="coerce")
    lead = (net - pd.Timestamp(snap_date, tz="UTC")).dt.total_seconds() / 86400
    cols = {c: df[c] if c in df else pd.Series([""] * len(df), index=df.index) for c in ("window_start", "window_end", "net_precision")}
    df["class"] = [
        resolve_class(n, ws, we, p)[0]
        for n, ws, we, p in zip(df["net"], cols["window_start"], cols["window_end"], cols["net_precision"])
    ]
    df["bucket"] = [bucket(x) if x == x else None for x in lead]
    return df.dropna(subset=["bucket"])


def main() -> int:
    rows = []
    for f in sorted(DATA.glob("upcoming_*.csv")):
        d = classify(pd.read_csv(f), f.stem[9:])
        for label in [b[2] for b in BUCKETS]:
            sub = d[d["bucket"] == label]
            if len(sub):
                rows.append({"snapshot": f.stem[9:], "bucket": label, "n": len(sub),
                             "timed_pct": round(100 * (sub["class"] == TIMED).mean(), 1)})
    out = pd.DataFrame(rows)
    out.to_csv(DATA / "precision_by_lead.csv", index=False)
    print(out.to_string(index=False))
    tot = pd.DataFrame(rows).groupby("bucket").apply(
        lambda g: (g["timed_pct"] * g["n"]).sum() / g["n"].sum(), include_groups=False
    ).reindex([b[2] for b in BUCKETS]).dropna()
    fig, ax = plt.subplots(figsize=(6.5, 4))
    ax.bar(tot.index, tot.values)
    ax.set_ylabel("% of NETs timed (hour or better)")
    ax.set_xlabel("Lead time to NET")
    ax.set_title("NET precision vs lead time (all snapshots pooled)")
    fig.text(0.5, 0.01, "Data: Launch Library 2 snapshots; pooled across weekly snapshots.", ha="center", fontsize=8, color="0.35")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(ROOT / "precision_by_lead.png", dpi=120)
    print(tot.round(1).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
