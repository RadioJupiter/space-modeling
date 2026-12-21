import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from turnover import classify_left, pair_turnover


def _prev():
    return pd.DataFrame({
        "id": ["flown", "ahead", "placeholder", "stays", "done"],
        "name": ["a", "b", "c", "d", "e"],
        "net": ["2026-12-03T10:00:00Z", "2026-12-20T10:00:00Z", "2026-12-31T00:00:00Z",
                "2026-12-15T10:00:00Z", "2026-12-01T10:00:00Z"],
        "status": ["Go", "Go", "TBD", "Go", "Success"],
    })


def _later():
    return pd.DataFrame({"id": ["stays", "new"], "net": ["2026-12-15T10:00:00Z", "2027-01-05T10:00:00Z"],
                         "status": ["Go", "TBD"]})


def test_left_classes():
    gone = classify_left(_prev(), _later(), "2026-12-08").set_index("id")
    assert set(gone.index) == {"flown", "ahead", "placeholder"}
    assert gone.loc["flown", "left_class"] == "left_due"
    assert gone.loc["ahead", "left_class"] == "left_not_due"
    assert gone.loc["placeholder", "left_class"] == "left_placeholder"


def test_pair_counts():
    s = pair_turnover(_prev(), _later(), "2026-12-08")
    assert s["upcoming_before"] == 4 and s["stayed"] == 1 and s["left"] == 3
    assert s["left_due"] == 1 and s["left_not_due"] == 1 and s["left_placeholder"] == 1
    assert s["new_in_list"] == 1
