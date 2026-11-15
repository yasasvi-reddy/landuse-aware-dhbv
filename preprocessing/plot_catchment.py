"""Sanity-check figure per catchment: land-use percentages, lag features, annual water balance.

    python plot_catchment.py [STAID ...]       # default: every file in data/processed/

Writes docs/phase2/figures/<STAID>.png.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from blocks import PROCESSED, annual, catchment_attrs, load_blocks  # noqa: E402
from definitions import CATEGORIES, MAJOR_TRANSITION_PP  # noqa: E402

FIG = Path(__file__).resolve().parents[1] / "docs" / "phase2" / "figures"
COLORS = {"urban": "#c0392b", "developed_open": "#f1948a", "agriculture": "#d4a017", "forest": "#2e7d32", "wetland_water": "#1f78b4",
          "other": "#9e9e9e"}


def plot(staid):
    a = annual(staid)
    b = load_blocks(staid, ("weather", "target"))
    meta = catchment_attrs(staid)
    nlcd = a[a.landuse_backfilled == 0]
    fig, ax = plt.subplots(4, 1, figsize=(10, 12), sharex=True, constrained_layout=True)

    ax[0].stackplot(nlcd.index, [nlcd[f"pct_{k}"] for k in CATEGORIES], labels=CATEGORIES,
                    colors=[COLORS[k] for k in CATEGORIES], alpha=0.85)
    ax[0].set_ylabel("% of basin")
    ax[0].set_ylim(0, 100)
    ax[0].legend(loc="lower left", fontsize=8, ncol=6)
    ax[0].set_title(f"{staid} {meta['name']} ({meta['cluster']}): Annual NLCD functional categories, 1985-2023")

    for k in CATEGORIES:
        ax[1].plot(nlcd.index, nlcd[f"change_3yr_{k}"], color=COLORS[k], label=k)
    ax[1].axhline(0, color="k", lw=0.6)
    ax[1].set_ylabel("3-yr change (pp)")
    ax[1].legend(fontsize=8, ncol=6)

    ax[2].bar(nlcd.index, nlcd.change_magnitude_1yr, color="#555", alpha=0.5, label="gross 1-yr change (% pixels)")
    ax[2].plot(nlcd.index, nlcd.change_magnitude_3yr, color="k", label="gross 3-yr change magnitude (% pixels)")
    ax[2].axhline(MAJOR_TRANSITION_PP, color="r", ls="--", lw=0.8, label=f"major transition = {MAJOR_TRANSITION_PP} pp")
    ax[2].set_ylabel("% of basin pixels")
    t2 = ax[2].twinx()
    t2.step(nlcd.index, nlcd.years_since_major_transition, where="post", color="tab:purple",
            label="years since major transition")
    t2.set_ylabel("years since transition", color="tab:purple")
    h1, l1 = ax[2].get_legend_handles_labels()
    h2, l2 = t2.get_legend_handles_labels()
    ax[2].legend(h1 + h2, l1 + l2, fontsize=8, loc="upper left")

    yr = b["weather"].groupby(b["weather"].index.year)[["prcp", "pet"]].sum()
    q = b["target"].groupby(b["target"].index.year)
    q_ann = q.q_mm.sum()
    meas = q.q_mm_measured.count() / q.q_mm.count()
    ax[3].plot(yr.index, yr.prcp, label="P (Daymet)", color="tab:blue")
    ax[3].plot(yr.index, yr.pet, label="PET (Hamon)", color="tab:orange")
    ax[3].plot(q_ann.index, q_ann, label="Q (NWIS, all days)", color="k")
    ax[3].axvspan(1980, 1985, color="0.9", label="warm-up (land use backfilled)")
    ax[3].set_ylabel("mm / year")
    t3 = ax[3].twinx()
    t3.plot(meas.index, meas * 100, color="tab:green", ls=":", label="% days measured")
    t3.set_ylim(0, 105)
    t3.set_ylabel("% days measured", color="tab:green")
    h1, l1 = ax[3].get_legend_handles_labels()
    h2, l2 = t3.get_legend_handles_labels()
    ax[3].legend(h1 + h2, l1 + l2, fontsize=8, ncol=3, loc="lower left")
    ax[3].set_xlim(1980, 2024)

    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{staid}.png", dpi=90)
    plt.close(fig)


if __name__ == "__main__":
    for s in sys.argv[1:] or sorted(p.stem for p in PROCESSED.glob("*.nc")):
        plot(s)
        print("plotted", s)
