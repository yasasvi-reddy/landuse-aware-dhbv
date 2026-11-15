"""Training-period water balance and Budyko position for the main-comparison catchments.

    python experiments/water_balance.py

P, PET (calibrated Hamon) and Q (all NWIS values, the dataset's runoff area) over the training water years;
runoff ratio, P - Q, (P - Q)/PET, aridity PET/P and the Fu (1981) parameter omega. Flags P - Q > PET, Q > P, and
E/P outside the Fu envelope for omega 1.5-4. Writes docs/phase3/water_balance_train.csv.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "preprocessing"))
from blocks import load_blocks  # noqa: E402
from definitions import TRAIN  # noqa: E402


def fu(ai, om):
    return 1 + ai - (1 + ai ** om) ** (1 / om)


def main():
    sel = pd.read_csv(ROOT / "docs" / "phase1" / "selected_catchments.csv", dtype={"STAID": str}).set_index("STAID")
    rows = []
    for s in sel.index[sel.main_comparison.astype(bool)]:
        b = load_blocks(s, ("weather", "target"))
        w, t = b["weather"].loc[TRAIN[0]:TRAIN[1]], b["target"].loc[TRAIN[0]:TRAIN[1]]
        p, pet = w.prcp.mean() * 365.25, w.pet.mean() * 365.25
        q, qm = t.q_mm.mean() * 365.25, t.q_mm_measured.mean() * 365.25
        e, ai, ei = p - q, pet / p, (p - q) / p
        try:
            om = brentq(lambda o: fu(ai, o) - ei, 1.0001, 50)
        except ValueError:
            om = np.nan
        flags = []
        if e > pet:
            flags.append("P-Q > PET")
        if e < 0:
            flags.append("Q > P")
        if not fu(ai, 1.5) <= ei <= fu(ai, 4.0):
            flags.append(f"E/P outside Fu envelope (omega 1.5-4: {fu(ai, 1.5):.2f}-{fu(ai, 4.0):.2f})")
        rows.append(dict(STAID=s, cluster=sel.at[s, "cluster"], P_mm=round(p), PET_mm=round(pet), Q_mm=round(q),
                         Q_measured_days_mm=round(qm), RR=round(q / p, 3), P_minus_Q_mm=round(e),
                         E_over_PET=round(e / pet, 3), aridity_PET_over_P=round(ai, 3), evap_index_E_over_P=round(ei, 3),
                         fu_omega=round(om, 2), flags="; ".join(flags)))
    out = pd.DataFrame(rows).set_index("STAID")
    out.to_csv(ROOT / "docs" / "phase3" / "water_balance_train.csv")
    print(out.to_string())


if __name__ == "__main__":
    main()
