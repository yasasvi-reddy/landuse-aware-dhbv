"""Uniform step-change screen of annual runoff ratio for the main-comparison catchments (docs/phase3/README.md).

    python experiments/step_change_screen.py

For each catchment, over WY1986-2023 (water years with >= 350 days of NWIS values):
  - annual runoff ratio RR = Q/P (Q: all NWIS daily values incl. estimated, converted with the dataset's runoff area;
    P: Daymet forcing)
  - Pettitt change point of RR, Mann-Kendall + Sen slope of RR, and of P (Pettitt and MK)
  - neighbour comparison: the nearest gauge from the 186-gauge screening pool that is not nested with the catchment
    and has >= 30 complete water years. Pettitt test on the difference RR_catchment - RR_neighbour: a significant
    change there means the catchment's change is not shared regionally.
  - USGS record rating from docs/phase3/record_ratings.csv
Applies the rule in docs/phase3/pre_training_checks.md and writes docs/phase3/step_change_screen.csv.
"""
import io
import sys
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "preprocessing"))
sys.path.insert(0, str(ROOT / "preprocessing" / "acquisition"))
from blocks import catchment_attrs, load_blocks  # noqa: E402
from common import CACHE, DOCS, load_gagesii, load_nwis  # noqa: E402

WY0, WY1 = 1986, 2023
ALPHA = 0.05
MIN_RR_CHANGE = 0.05  # absolute runoff-ratio shift considered material


def wy(idx):
    return idx.year + (idx.month >= 10)


def pettitt(x):
    x = np.asarray(x, float)
    n = len(x)
    s = np.sign(x[:, None] - x[None, :])
    u = np.array([s[:k + 1, k + 1:].sum() for k in range(n - 1)])
    k = int(np.argmax(np.abs(u)))
    kk = abs(u[k])
    return k, min(1.0, 2 * np.exp(-6 * kk ** 2 / (n ** 3 + n ** 2)))


def mann_kendall(y):
    y = np.asarray(y, float)
    n = len(y)
    s = sum(np.sign(y[j] - y[i]) for i in range(n) for j in range(i + 1, n))
    var = n * (n - 1) * (2 * n + 5) / 18
    z = (s - np.sign(s)) / sqrt(var) if s else 0.0
    p = 2 * (1 - 0.5 * (1 + erf(abs(z) / sqrt(2))))
    slope = np.median([(y[j] - y[i]) / (j - i) for i in range(n) for j in range(i + 1, n)])
    return slope, p


def annual(q_mm, p_mm):
    d = pd.DataFrame({"Q": q_mm, "P": p_mm}).dropna(subset=["P"])
    d["wy"] = wy(d.index)
    a = d.groupby("wy").agg(Q=("Q", "sum"), nQ=("Q", "count"), P=("P", "sum"))
    a = a[(a.nQ >= 350) & (a.index >= WY0) & (a.index <= WY1)]
    a["RR"] = a.Q / a.P
    return a


def pixel_prcp(staid):
    """Daymet single-pixel prcp from the screening cache (pool gauges without full downloads)."""
    t = (CACHE / "daymet_pixel" / f"{staid}.csv").read_text().splitlines()
    h = next(i for i, ln in enumerate(t) if ln.startswith("year,yday"))
    d = pd.read_csv(io.StringIO("\n".join(t[h:])))
    d.index = pd.to_datetime(d.year.astype(str), format="%Y") + pd.to_timedelta(d.yday - 1, unit="D")
    return d.iloc[:, 2]


def q_mm(staid, area):
    return load_nwis(staid).q_cfs * 0.0283168 * 86400 / (area * 1e6) * 1000


def main():
    g = load_gagesii()
    sel = pd.read_csv(DOCS / "selected_catchments.csv", dtype={"STAID": str}).set_index("STAID")
    main_set = sel[sel.main_comparison.astype(bool)].index
    pool = pd.read_csv(DOCS / "screening_ranked.csv", dtype={"STAID": str}).set_index("STAID")
    ratings = pd.read_csv(ROOT / "docs" / "phase3" / "record_ratings.csv", dtype={"STAID": str}).set_index("STAID")

    neighbour_annual = {}

    def nb_annual(s):
        if s not in neighbour_annual:
            try:
                neighbour_annual[s] = annual(q_mm(s, g.at[s, "DRAIN_SQKM"]), pixel_prcp(s))
            except Exception:
                neighbour_annual[s] = None
        return neighbour_annual[s]

    rows = []
    for s in main_set:
        w = load_blocks(s, ("weather",))["weather"]
        a = annual(q_mm(s, float(catchment_attrs(s)["runoff_area_km2"])), w.prcp)  # the dataset's runoff area
        k, p_rr = pettitt(a.RR.values)
        cp = a.index[k]
        before, after = a.RR[a.index <= cp].mean(), a.RR[a.index > cp].mean()
        slope_rr, p_mk = mann_kendall(a.RR.values)
        _, p_pet_p = pettitt(a.P.values)
        slope_p, p_mk_p = mann_kendall(a.P.values)

        nested = set(str(pool.at[s, "nested_upstream_candidates"]).split(";")) | \
            set(str(pool.at[s, "nested_downstream_candidates"]).split(";"))
        lat, lon = g.at[s, "LAT_GAGE"], g.at[s, "LNG_GAGE"]
        cand = pool.drop(index=[s], errors="ignore")
        cand = cand[~cand.index.isin(nested)]
        dist = np.hypot((cand.LAT_GAGE - lat) * 111, (cand.LNG_GAGE - lon) * 111 * np.cos(np.radians(lat)))
        nb, nb_dist, p_diff, nb_rr = None, np.nan, np.nan, (np.nan, np.nan)
        for c in dist.sort_values().index[:8]:
            na = nb_annual(c)
            if na is None or len(na) < 30:
                continue
            j = a.join(na[["RR"]], rsuffix="_nb", how="inner")
            if len(j) < 30:
                continue
            _, p_diff = pettitt((j.RR - j.RR_nb).values)
            nb, nb_dist = c, float(dist[c])
            nb_rr = (na.RR[na.index <= cp].mean(), na.RR[na.index > cp].mean())
            break

        rr_shift = after - before
        material = p_rr < ALPHA and abs(rr_shift) >= MIN_RR_CHANGE
        p_flat = p_pet_p >= ALPHA and p_mk_p >= ALPHA
        local = (nb is not None) and (p_diff < ALPHA)
        rating = ratings.at[s, "record_rating"] if s in ratings.index else "not retrieved"
        weak_rating = isinstance(rating, str) and ("fair" in rating.split("except")[0].lower()
                                                   or "poor" in rating.split("except")[0].lower())
        # Every selected catchment urbanized over the record, so a land-use effect predicts a runoff-ratio INCREASE.
        direction = "consistent with urbanization (increase)" if rr_shift > 0 else "opposite to urbanization (decrease)"
        if material and p_flat and local:
            verdict = ("FLAG: exclusion candidate" if rr_shift < 0
                       else "FLAG: review (could be the land-use signal itself)")
        elif material or (p_rr < ALPHA) or (p_mk < ALPHA and abs(slope_rr) * 10 >= 0.02):
            verdict = "caveat"
        else:
            verdict = "normal"
        rows.append({
            "STAID": s, "cluster": sel.at[s, "cluster"], "n_wy": len(a), "rr_mean": round(a.RR.mean(), 3),
            "pettitt_cp_after_wy": int(cp), "pettitt_p": round(p_rr, 4), "rr_before": round(before, 3),
            "rr_after": round(after, 3), "rr_shift": round(rr_shift, 3),
            "sen_rr_per_decade": round(slope_rr * 10, 4), "mk_rr_p": round(p_mk, 4),
            "p_pettitt_p": round(p_pet_p, 3), "p_sen_mm_per_decade": round(slope_p * 10, 1), "p_mk_p": round(p_mk_p, 3),
            "neighbour": nb, "neighbour_name": pool.at[nb, "STANAME"][:32] if nb else None,
            "neighbour_km": round(nb_dist, 1), "neighbour_rr_before": round(nb_rr[0], 3),
            "neighbour_rr_after": round(nb_rr[1], 3), "diff_pettitt_p": round(p_diff, 4),
            "record_rating": rating, "weak_rating": weak_rating, "direction": direction, "verdict": verdict})
    out = pd.DataFrame(rows).set_index("STAID")
    out.to_csv(ROOT / "docs" / "phase3" / "step_change_screen.csv")
    pd.set_option("display.width", 250)
    print(out[["cluster", "rr_mean", "pettitt_cp_after_wy", "pettitt_p", "rr_before", "rr_after", "mk_rr_p",
               "p_mk_p", "p_pettitt_p", "neighbour", "neighbour_km", "diff_pettitt_p", "weak_rating",
               "verdict"]].to_string())


if __name__ == "__main__":
    main()
