"""Synthetic tests for experiments/prereg_itemC_analysis.py (prereg-itemC-v1 §5-8). No real result is read."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import prereg_itemC_analysis as c  # noqa: E402


def test_itemC_outcomes():
    rng = np.random.default_rng(5)
    a = rng.uniform(0.5, 0.8, 18)
    j = lambda: rng.normal(0, 0.002, 18)
    s1 = c.stage1({"A": a, "B": a + j(), "C": a + j()}, 0.021)
    assert not s1["C_beats_A"] and s1["outcome"] == "Not selected (no gain over A)"
    s1 = c.stage1({"A": a, "B": a + j(), "C": a + 0.05 + j()}, 0.021)
    assert s1["C_beats_A"] and s1["C_beats_B"] and s1["outcome"] is None
    cc = a + 0.05 + j()
    assert c.stage2({"C": cc, "Cs": cc + j(), "Ct": a + j()}, 0.021)["outcome"] == "Not selected (flexibility)"
    assert c.stage2({"C": cc, "Cs": a + j(), "Ct": a + j()}, 0.021)["outcome"] == "Selected: change information"
    assert c.stage2({"C": cc, "Cs": a + j(), "Ct": cc + 0.1 * j()}, 0.021)["outcome"] == "Selected: time-trend-like"
    return "ok"


if __name__ == "__main__":
    print(test_itemC_outcomes(), "PASSED: item C outcome logic")
