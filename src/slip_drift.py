#!/usr/bin/env python3
"""Cumulative NET drift per launch across all data/upcoming_*.csv snapshots.

For each launch seen in 2+ snapshots with a timed NET (hour precision or better),
drift = last timed NET - first timed NET, in days. Writes data/slip_drift.csv and
slip_drift.png (top drifters). Placeholder dates are ignored (see precision.py).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from launch_slip import annotate_precision

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def drift_table(frames: list[pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for i, f in enumerate(frames):
        f = annotate_precision(f.copy())
        f = f[f["precision"] == "timed"].copy()
        f["snap"] = i
        f["net_dt"] = pd.to_datetime(f["net"], utc=True)
        rows.append(f[["id", "name", "snap", "net_dt"]])
    cols = ["id", "name", "snapshots", "first_net", "last_net", "drift_days"]
    if not rows:
        return pd.DataFrame(columns=cols)
    al = pd.concat(rows).sort_values(["id", "snap"])
    out = []
    for lid, g in al.groupby("id"):
        if len(g) < 2:
            continue
        d = (g["net_dt"].iloc[-1] - g["net_dt"].iloc[0]).total_seconds() / 86400
        out.append((lid, g["name"].iloc[-1], len(g), g["net_dt"].iloc[0], g["net_dt"].iloc[-1], round(d, 3)))
    res = pd.DataFrame(out, columns=cols)
    return res.sort_values("drift_days", ascending=False).reset_index(drop=True)


def main() -> int:
    files = sorted(DATA.glob("upcoming_*.csv"))
    res = drift_table([pd.read_csv(p) for p in files])
    res.to_csv(DATA / "slip_drift.csv", index=False)
    print(f"{len(files)} snapshots, {len(res)} launches with 2+ timed observations")
    print(res.head(10).to_string(index=False))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed; skipping chart")
        return 0
    top = res.head(12).iloc[::-1]
    if top.empty:
        return 0
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(top["name"].str.slice(0, 40), top["drift_days"], color="#c0392b")
    ax.set_xlabel("Cumulative NET drift (days, timed NETs only)")
    ax.set_title("Largest launch schedule drift across weekly snapshots")
    fig.tight_layout()
    fig.savefig(ROOT / "slip_drift.png", dpi=120)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
