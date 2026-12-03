"""Synthetic tests for experiments/prereg_final_test.py (final stages of prereg-item9-v1 / prereg-itemC-v1)."""
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
import prereg_final_test as f  # noqa: E402


def test_final_stage():
    rng = np.random.default_rng(3)
    a = rng.uniform(0.5, 0.8, 18)
    j = lambda: rng.normal(0, 0.002, 18)
    win = f.final(a + 0.05 + j(), {"A": a, "B": a + j()})
    assert win["final_win"] == {"candidate_vs_A": True, "candidate_vs_B": True} and win["margin"] == 0.021
    lose = f.final(a + j(), {"A": a})
    assert lose["final_win"] == {"candidate_vs_A": False}
    # gate: without a selection result saying "selected", the script refuses (no test-period evaluation)
    for item, gate in (("9", "docs/phase4/item9/selection_result.json"), ("C", "docs/phase4/itemC/stage2_result.json")):
        if not (ROOT / gate).exists():
            r = subprocess.run([sys.executable, "experiments/prereg_final_test.py", "--item", item], cwd=ROOT,
                               capture_output=True, text=True)
            assert r.returncode != 0 and "not allowed" in r.stderr, (item, r.stderr)
    return "ok"


if __name__ == "__main__":
    print(test_final_stage(), "PASSED: final-stage logic and gate")
