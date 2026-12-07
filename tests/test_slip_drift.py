import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from slip_drift import drift_table


def test_drift_accumulates_and_ignores_placeholders():
    a = pd.DataFrame({"id": ["x", "y"], "name": ["A | x", "B | y"], "net": ["2026-11-01T12:00:00Z", "2026-11-30T00:00:00Z"]})
    b = pd.DataFrame({"id": ["x", "y"], "name": ["A | x", "B | y"], "net": ["2026-11-03T12:00:00Z", "2026-12-02T09:00:00Z"]})
    c = pd.DataFrame({"id": ["x"], "name": ["A | x"], "net": ["2026-11-06T12:00:00Z"]})
    r = drift_table([a, b, c]).set_index("id")
    assert list(r.index) == ["x"]
    assert r.loc["x", "drift_days"] == 5.0 and r.loc["x", "snapshots"] == 3
