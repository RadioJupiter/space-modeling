import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from precision_by_lead import bucket, classify


def test_bucket():
    assert bucket(3) == "0-7 d" and bucket(20) == "14-30 d" and bucket(-1) is None


def test_classify_placeholder_vs_timed():
    df = pd.DataFrame({"net": ["2026-12-31T00:00:00Z", "2026-12-03T10:00:00Z"],
                       "status": ["Go", "Go"]})
    d = classify(df, "2026-12-01")
    assert list(d["class"]) == ["coarse", "timed"]
    assert list(d["bucket"]) == ["30+ d", "0-7 d"] or list(d["bucket"]) == ["14-30 d", "0-7 d"]
