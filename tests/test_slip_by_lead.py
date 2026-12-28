import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from slip_by_lead import bucket, summarize, timed_with_lead


def test_bucket_edges():
    assert bucket(0) == "0-7 d"
    assert bucket(6.9) == "0-7 d"
    assert bucket(7) == "7-14 d"
    assert bucket(14) == "14-30 d"
    assert bucket(30) == "30+ d"
    assert bucket(-0.5) == "0-7 d"
    assert bucket(float("nan")) is None


def _snap(rows):
    return pd.DataFrame(rows)


def test_slip_counted_only_when_both_timed_and_bucketed_by_lead():
    # Earlier snapshot date 2026-12-01.
    # close: timed, lead ~2 d, slips by 3 d
    # far: timed, lead ~20 d, unchanged
    # placeholder: month-end 00:00, must be excluded even if the date moves
    a = _snap({
        "id": ["close", "far", "ph"],
        "name": ["Close | A", "Far | B", "Place | C"],
        "net": ["2026-12-03T12:00:00Z", "2026-12-21T12:00:00Z", "2026-12-31T00:00:00Z"],
        "status": ["Go", "Go", "TBD"],
        "window_start": ["2026-12-03T12:00:00Z", "2026-12-21T12:00:00Z", "2026-12-31T00:00:00Z"],
        "window_end": ["2026-12-03T16:00:00Z", "2026-12-21T16:00:00Z", "2026-12-31T00:00:00Z"],
        "net_precision": ["Minute", "Minute", "Month"],
    })
    b = _snap({
        "id": ["close", "far", "ph"],
        "name": ["Close | A", "Far | B", "Place | C"],
        "net": ["2026-12-06T12:00:00Z", "2026-12-21T12:00:00Z", "2027-01-31T00:00:00Z"],
        "status": ["Go", "Go", "TBD"],
        "window_start": ["2026-12-06T12:00:00Z", "2026-12-21T12:00:00Z", "2027-01-31T00:00:00Z"],
        "window_end": ["2026-12-06T16:00:00Z", "2026-12-21T16:00:00Z", "2027-01-31T00:00:00Z"],
        "net_precision": ["Minute", "Minute", "Month"],
    })
    timed = timed_with_lead(a, b, "2026-12-01")
    assert set(timed["id"]) == {"close", "far"}
    by_id = timed.set_index("id")
    assert by_id.loc["close", "bucket"] == "0-7 d"
    assert bool(by_id.loc["close", "slipped"])
    assert by_id.loc["far", "bucket"] == "14-30 d"
    assert not bool(by_id.loc["far", "slipped"])
    summary = summarize(timed).set_index("bucket")
    assert summary.loc["0-7 d", "timed"] == 1
    assert summary.loc["0-7 d", "slipped"] == 1
    assert summary.loc["14-30 d", "timed"] == 1
    assert summary.loc["14-30 d", "slipped"] == 0
    assert summary.loc["7-14 d", "timed"] == 0
