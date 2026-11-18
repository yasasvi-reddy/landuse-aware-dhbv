"""Slide figures from frozen dataset-v2 and the v2 runs (docs/slides/).

    python experiments/make_slides.py

catchment_map.png  : 18 main catchments (outlines = the basin.geojson each dataset-v2 file was built from; NHDPlus HR
                     where rebuilt), gauges, connectivity (9 connected, 6 directed edges), the 3 excluded catchments,
                     and NLCD urban 1985 vs 2023 for the main catchment with the largest urban gain.
results_chart.png  : median over the 18 of 5-seed mean test NSE for A, B, B-shuffled, B-time (per-seed medians and
                     their range), per-catchment paired difference B - A with the bootstrap 95% CI, and a numbers table.
                     Numbers are recomputed from the run folders with experiments/compare_models.py's functions (same
                     bootstrap RNG sequence) and checked against docs/phase4/comparison_v2/comparison.json.
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import rasterio
import xarray as xr
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely.geometry import box

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "models"))
sys.path.insert(0, str(ROOT / "experiments"))
from data import DATASET_TAG, verify_frozen_dataset  # noqa: E402

OUT = ROOT / "docs" / "slides"
RAW = ROOT / "data" / "raw"
CRS = "EPSG:5070"
C_CONN, C_UNCONN, C_EXCL = "#1f5fa8", "#e08214", "#444444"
plt.rcParams.update({"font.size": 15, "axes.titlesize": 17, "axes.labelsize": 16, "legend.fontsize": 14,
                     "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white"})


def short_name(staname):
    """Readable name from the USGS station name, e.g. 'DES PLAINES RIVER NEAR GURNEE, IL' -> 'Des Plaines R. (Gurnee)'."""
    s = staname.split(",")[0].upper()
    for sep in (" AT ", " NEAR ", " NR ", " BELOW "):
        if sep in s:
            name, loc = s.split(sep, 1)
            break
    else:
        name, loc = s, ""
    name = name.title().replace("Creek", "Cr.").replace("River", "R.").replace(" Cr ", " Cr. ").replace("Ck", "Cr.")
    if name.endswith(" Cr"):
        name += "."
    import re
    name = re.sub(r"\bMc([a-z])", lambda m: "Mc" + m.group(1).upper(), name)
    loc = loc.title().replace(" Ind.", "").replace(" Ind", "").replace("Road", "Rd").split(" Near ")[0].strip()
    return name, loc


def load_catalog():
    verify_frozen_dataset()
    man = pd.read_csv(ROOT / "docs" / "phase4" / "dataset-v2" / "dataset_manifest.csv", dtype={"staid": str})
    sel = pd.read_csv(ROOT / "docs" / "phase1" / "selected_catchments.csv", dtype={"STAID": str}).set_index("STAID")
    cm = pd.read_csv(ROOT / "docs" / "phase1" / "cluster_metrics.csv")
    edges = [tuple(e.strip().split("->")) for es in cm.edges.dropna() for e in es.split(";")]
    rows = []
    for r in man.itertuples():
        with xr.open_dataset(ROOT / r.file, engine="netcdf4") as d:
            a = dict(d.attrs)
        with xr.open_dataset(ROOT / r.file, group="annual", engine="netcdf4") as d:
            an = d.load().to_dataframe()
        geom = gpd.read_file(RAW / r.staid / "basin.geojson").to_crs(CRS).geometry.iloc[0]
        name, loc = short_name(sel.at[r.staid, "STANAME"])
        rows.append({"staid": r.staid, "main": bool(r.main_comparison), "cluster": a["cluster"], "name": name,
                     "loc": loc, "outline_source": a["basin_outline_source"], "geometry": geom,
                     "lat": sel.at[r.staid, "LAT_GAGE"], "lon": sel.at[r.staid, "LNG_GAGE"],
                     "urban_1985": float(an.at[1985, "pct_urban"]), "urban_2023": float(an.at[2023, "pct_urban"])})
    cat = gpd.GeoDataFrame(rows, crs=CRS).set_index("staid")
    pts = gpd.GeoSeries(gpd.points_from_xy(cat.lon, cat.lat), crs="EPSG:4326", index=cat.index).to_crs(CRS)
    cat["gx"], cat["gy"] = pts.x, pts.y
    connected = {s for e in edges for s in e}
    cat["connected"] = cat.index.isin(connected)
    dup = cat.name.duplicated(keep=False) | cat.name.apply(
        lambda n: any(o != n and o.startswith(n) for o in cat.name))
    cat["label"] = np.where(dup, cat.name + "\n(" + cat["loc"] + ")", cat.name)
    assert all(cat.loc[list(e), "main"].all() for e in edges), "an edge touches an excluded catchment"
    return cat, edges


def draw_catchments(ax, cat, edges, extent, label_offsets=None):
    label_offsets = label_offsets or {}
    x0, y0, x1, y1 = extent
    vis = cat[cat.geometry.intersects(box(x0, y0, x1, y1))]
    vis = vis.assign(area=vis.geometry.area).sort_values("area", ascending=False)
    for s, r in vis.iterrows():
        if r.main:
            c = C_CONN if r.connected else C_UNCONN
            gpd.GeoSeries([r.geometry]).plot(ax=ax, facecolor=c, alpha=0.18, edgecolor="none")
            gpd.GeoSeries([r.geometry]).plot(ax=ax, facecolor="none", edgecolor=c, linewidth=2.2)
        else:
            gpd.GeoSeries([r.geometry]).plot(ax=ax, facecolor="none", edgecolor=C_EXCL, linewidth=1.8,
                                             linestyle="--")
    for u, d in edges:
        if u in vis.index and d in vis.index:
            ax.annotate("", xy=(cat.at[d, "gx"], cat.at[d, "gy"]), xytext=(cat.at[u, "gx"], cat.at[u, "gy"]),
                        arrowprops=dict(arrowstyle="-|>,head_length=0.9,head_width=0.45", lw=2.6, color="black",
                                        shrinkA=7, shrinkB=7, connectionstyle="arc3,rad=0.15"), zorder=6)
    for s, r in vis.iterrows():
        if r.main:
            ax.plot(r.gx, r.gy, "o", ms=10, mfc=C_CONN if r.connected else C_UNCONN, mec="black", mew=1.2, zorder=7)
        else:
            ax.plot(r.gx, r.gy, "o", ms=13, mfc="none", mec=C_EXCL, mew=2.4, zorder=7)
        dx, dy = label_offsets.get(s, (6, 6))
        txt = r.label if r.main else f"{r.label}\nexcluded, reported separately"
        ax.annotate(txt, (r.gx, r.gy), xytext=(dx, dy), textcoords="offset points", fontsize=13,
                    ha="right" if dx < 0 else "left", va="center",
                    fontstyle="normal" if r.main else "italic", color="black" if r.main else C_EXCL, zorder=8,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.75))
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_aspect("equal")


def extent_of(cat, staids, pad=0.12):
    b = cat.loc[staids].total_bounds
    w, h = b[2] - b[0], b[3] - b[1]
    m = pad * max(w, h)
    return (b[0] - m, b[1] - m, b[2] + m, b[3] + m)


def urban_panel(axs, staid, cat):
    geom = cat.at[staid, "geometry"]
    for ax, year in zip(axs, (1985, 2023)):
        with rasterio.open(RAW / staid / "nlcd" / f"Annual_NLCD_LndCov_{year}.tif") as src:
            g = gpd.GeoSeries([geom], crs=CRS).to_crs(src.crs).iloc[0]
            win = from_bounds(*g.bounds, transform=src.transform).round_offsets().round_lengths()
            arr = src.read(1, window=win)
            tr = src.window_transform(win)
            inside = ~geometry_mask([g], out_shape=arr.shape, transform=tr)
        img = np.full(arr.shape + (3,), 1.0)
        img[inside] = (0.86, 0.86, 0.86)                                      # other land cover
        img[inside & (arr == 21)] = (0.99, 0.80, 0.70)                        # developed, open space
        img[inside & np.isin(arr, (22, 23, 24))] = (0.80, 0.10, 0.10)         # urban (NLCD 22-24)
        ext = (tr.c, tr.c + tr.a * arr.shape[1], tr.f + tr.e * arr.shape[0], tr.f)
        ax.imshow(img, extent=ext, interpolation="nearest")
        gpd.GeoSeries([g], crs=src.crs).plot(ax=ax, facecolor="none", edgecolor="black", linewidth=1.2)
        ax.set_title(f"{year}\n{cat.at[staid, f'urban_{year}']:.1f}% urban", fontsize=15)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_aspect("equal")


def catchment_map():
    cat, edges = load_catalog()
    main = cat[cat.main]
    n_main, n_conn, n_edges = len(main), int(main.connected.sum()), len(edges)
    assert (n_main, n_conn, n_edges) == (18, 9, 6), (n_main, n_conn, n_edges)
    states = gpd.read_file(RAW / "_basemap" / "cb_2023_us_state_20m.zip").to_crs(CRS)
    gain = (main.urban_2023 - main.urban_1985).sort_values(ascending=False)
    top = gain.index[0]

    fig = plt.figure(figsize=(21, 14))
    gs = fig.add_gridspec(2, 4, height_ratios=[1.3, 1], width_ratios=[1, 1, 1, 1.25], hspace=0.14, wspace=0.08)
    ax_o = fig.add_subplot(gs[0, :3])
    ax_chi = fig.add_subplot(gs[0, 3])
    ax_ind, ax_clt, ax_atl = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1]), fig.add_subplot(gs[1, 2])
    sub = gs[1, 3].subgridspec(1, 2, wspace=0.06)
    ax_u = [fig.add_subplot(sub[0, 0]), fig.add_subplot(sub[0, 1])]

    panels = {
        "A  Chicago - Milwaukee": (ax_chi, [s for s in main.index if main.at[s, "cluster"] in
                                            ("des_plaines", "isolated_calumet", "root_river", "fox_river",
                                             "isolated_hickory", "isolated_kress")]),
        "B  Indianapolis": (ax_ind, [s for s in main.index if main.at[s, "cluster"] == "indiana"]),
        "C  Charlotte": (ax_clt, [s for s in cat.index if cat.at[s, "cluster"] == "charlotte"]),
        "D  Atlanta": (ax_atl, [s for s in main.index if main.at[s, "cluster"] == "atlanta"]),
    }
    covered = set()
    offsets = {"05528000": (10, 0), "05527800": (10, 4), "05529000": (10, -10), "05528500": (-10, 0),
               "04087220": (-10, 4), "04087240": (10, -4), "05540060": (10, -8), "05551200": (-10, 4),
               "05551700": (-10, -4), "05539000": (-10, -10), "05536255": (10, 0), "03361850": (10, 6),
               "03362000": (-10, 0), "03362500": (10, -10), "02146600": (10, 0), "02146750": (10, -26),
               "02142900": (-10, 0), "02334885": (-10, 0), "02337000": (10, -8)}
    for title, (ax, ids) in panels.items():
        ext = extent_of(cat, ids)
        states.boundary.plot(ax=ax, color="#999999", linewidth=1.0)
        draw_catchments(ax, cat, edges, ext, offsets)
        ax.set_title(title, loc="left", fontweight="bold")
        covered |= set(ids)
        ax_o.add_patch(Rectangle((ext[0], ext[1]), ext[2] - ext[0], ext[3] - ext[1], fill=False, lw=1.8,
                                 ec="black", zorder=9))
        ax_o.annotate(title.split()[0], (ext[2], ext[1]), xytext=(4, -2), textcoords="offset points",
                      fontsize=16, fontweight="bold", va="top", zorder=10)

    # overview
    ob = states[states.STUSPS.isin(["TX", "OK", "AR", "LA", "MS", "AL", "GA", "FL", "SC", "NC", "TN", "KY", "VA",
                                    "WV", "OH", "IN", "IL", "MO", "KS", "IA", "WI", "MI", "MN", "NE", "PA", "MD",
                                    "DE", "NJ", "NY", "SD"])]
    x0, y0, x1, y1 = cat.total_bounds
    pad = 1.2e5
    states.plot(ax=ax_o, facecolor="#f7f7f7", edgecolor="#999999", linewidth=0.9)
    for s, r in cat.iterrows():
        if r.main:
            ax_o.plot(r.gx, r.gy, "o", ms=8, mfc=C_CONN if r.connected else C_UNCONN, mec="black", mew=0.8, zorder=7)
        else:
            ax_o.plot(r.gx, r.gy, "o", ms=12, mfc="none", mec=C_EXCL, mew=2.2, zorder=7)
            if s not in covered:
                dx = -10 if s == "05427948" else 10
                ax_o.annotate(f"{r.label}\nexcluded, reported separately", (r.gx, r.gy), xytext=(dx, 0),
                              textcoords="offset points", fontsize=13, fontstyle="italic", color=C_EXCL,
                              ha="right" if dx < 0 else "left", va="center",
                              bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    ax_o.set_xlim(x0 - pad, x1 + pad)
    ax_o.set_ylim(y0 - pad, y1 + pad)
    ax_o.set_xticks([])
    ax_o.set_yticks([])
    ax_o.set_aspect("equal")
    ax_o.set_title("Gauges and zoom panels", loc="left", fontweight="bold")

    urban_panel(ax_u, top, cat)
    nm = cat.at[top, "name"]
    ax_u[0].text(0, 1.25, f"E  Largest urban gain (main set):\n{nm} {top}, +{gain.iloc[0]:.1f} pp",
                 transform=ax_u[0].transAxes, fontsize=16, fontweight="bold", va="bottom")
    ax_u[0].legend(handles=[Patch(fc=(0.80, 0.10, 0.10), label="urban (NLCD 22-24)"),
                            Patch(fc=(0.99, 0.80, 0.70), label="developed open (21)"),
                            Patch(fc=(0.86, 0.86, 0.86), label="other")],
                   loc="upper left", bbox_to_anchor=(0, -0.02), ncol=1, fontsize=12, frameon=False)

    handles = [Patch(fc=C_CONN, alpha=0.5, ec=C_CONN, lw=2, label=f"connected catchment ({n_conn})"),
               Patch(fc=C_UNCONN, alpha=0.5, ec=C_UNCONN, lw=2, label=f"other main catchment ({n_main - n_conn})"),
               Line2D([], [], marker="o", ls="", ms=10, mfc="white", mec="black", label="gauge"),
               Line2D([], [], color="black", lw=2.6, marker=">", ms=9, label="directed edge, upstream -> downstream"),
               Line2D([], [], marker="o", ls="--", ms=12, mfc="none", mec=C_EXCL, mew=2.2, color=C_EXCL,
                      label="excluded, reported separately (3)")]
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, 0.005))
    fig.suptitle(f"Study catchments ({DATASET_TAG}): {n_main} main, {n_conn} connected, {n_edges} edges",
                 fontsize=22, fontweight="bold", y=0.985)
    fig.text(0.5, 0.045, "Outlines: basin polygons used to build dataset-v2 (NHDPlus HR where rebuilt: "
             + ", ".join(cat.index[cat.outline_source == "nhdplushr"]) + "; others NLDI). "
             "Urban % from the dataset-v2 annual NLCD table.", ha="center", fontsize=12.5, color="#333333")
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "catchment_map.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return {"n_main": n_main, "n_connected": n_conn, "n_edges": n_edges, "largest_urban_gain": top,
            "urban_1985": round(cat.at[top, "urban_1985"], 2), "urban_2023": round(cat.at[top, "urban_2023"], 2),
            "excluded_larger_gain": {s: round(cat.at[s, "urban_2023"] - cat.at[s, "urban_1985"], 1)
                                     for s in cat.index[~cat.main]
                                     if cat.at[s, "urban_2023"] - cat.at[s, "urban_1985"] > gain.iloc[0]}}


def results_chart():
    import compare_models as cm
    cm.RUN_PREFIX.update({"B": "model_B_v2_seed", "Bs": "model_Bs_v2_seed", "Bt": "model_Bt_v2_seed"})
    from data import main_comparison_staids
    st = main_comparison_staids()
    models = ["A", "B", "Bs", "Bt"]
    label = {"A": "A\nstatic", "B": "B\ndynamic land use", "Bs": "B-shuffled", "Bt": "B-time"}
    keep = ["nse_test", "kge_test"]
    raw = {m: cm.load_model(m) for m in models}
    raw = {m: d[d.STAID.isin(st)] for m, d in raw.items()}
    means = {m: raw[m].groupby("STAID")[keep].mean().loc[st] for m in models}
    per_seed = {m: raw[m].groupby("seed").nse_test.median() for m in models}

    # same comparison order and RNG sequence as compare_models.main -> identical bootstrap CIs
    rng = np.random.default_rng(cm.BOOT_SEED)
    sub, _ = cm.subset_and_years(st)
    m_all = {m: raw[m].groupby("STAID")[["nse_test"]].mean() for m in models}
    pairs = [("A", "B"), ("A", "Bs"), ("A", "Bt"), ("Bs", "B"), ("Bt", "B")]
    tests = {}
    for base, other in pairs:
        tests[(other, base)] = cm.compare(base, other, m_all, st, rng)
        cm.compare(base, other, m_all, sub, rng)  # keep the RNG sequence of the committed comparison

    ref = json.loads((ROOT / "docs" / "phase4" / "comparison_v2" / "comparison.json").read_text())
    diffs = []
    for (o, b), t in tests.items():
        r = ref["tests"][f"{o}_vs_{b}"]["all18"]
        for k in ("diff_of_medians", "median_paired_diff", "wilcoxon_p", "ci95_median_paired_diff", "n_improved"):
            if not np.allclose(np.atleast_1d(t[k]), np.atleast_1d(r[k]), atol=1e-9):
                diffs.append(f"{o} vs {b} {k}: chart {t[k]} vs comparison.json {r[k]}")
    for m in models:
        if abs(float(means[m].nse_test.median()) - ref["primary_metric"][m]) > 1e-9:
            diffs.append(f"primary {m}: chart {means[m].nse_test.median()} vs comparison.json {ref['primary_metric'][m]}")

    verdict = {("B", "A"): "not met (no win)", ("Bs", "A"): "equivalent within δ", ("Bt", "A"): "no difference shown",
               ("B", "Bs"): "B worse", ("B", "Bt"): "INCONCLUSIVE"}
    pretty = {"A": "A", "B": "B", "Bs": "B-shuffled", "Bt": "B-time"}

    fig = plt.figure(figsize=(20, 11.25))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.55, 1], width_ratios=[1, 1.15], hspace=0.38, wspace=0.42)
    ax1, ax2, axt = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1]), fig.add_subplot(gs[1, :])

    for i, m in enumerate(models):
        ps = per_seed[m].values
        prim = float(means[m].nse_test.median())
        ax1.vlines(i, ps.min(), ps.max(), color="#555555", lw=3, zorder=2)
        for cap in (ps.min(), ps.max()):
            ax1.hlines(cap, i - 0.12, i + 0.12, color="#555555", lw=3, zorder=2)
        ax1.scatter(np.full(len(ps), i) + np.linspace(-0.06, 0.06, len(ps)), ps, s=70, color="white",
                    edgecolor="black", lw=1.5, zorder=3, label="median of one seed" if i == 0 else None)
        ax1.scatter([i], [prim], s=260, marker="D", color=C_CONN if m == "B" else "black", zorder=4,
                    label="median of 5-seed means (primary)" if i == 0 else None)
        ax1.annotate(f"{prim:.3f}", (i, prim), xytext=(16, -6), textcoords="offset points", fontsize=15,
                     fontweight="bold")
    ax1.set_xticks(range(len(models)), [label[m] for m in models])
    ax1.set_xlim(-0.5, len(models) - 0.5)
    ax1.set_ylabel("median test NSE over 18 catchments")
    ax1.set_title("Test NSE (WY2005-2023), 5 seeds per model\nbar = range of the 5 per-seed medians", loc="left")
    ax1.legend(loc="lower left", frameon=False)
    ax1.grid(axis="y", color="#e5e5e5")

    d = (means["B"].nse_test - means["A"].nse_test).sort_values()
    y = np.arange(len(d))
    t = tests[("B", "A")]
    lo, hi = t["ci95_median_paired_diff"]
    ax2.axvspan(lo, hi, color=C_CONN, alpha=0.18, label=f"bootstrap 95% CI of median [{lo:+.3f}, {hi:+.3f}]")
    ax2.axvline(t["median_paired_diff"], color=C_CONN, lw=3, label=f"median paired difference {t['median_paired_diff']:+.3f}")
    ax2.axvline(0, color="black", lw=1.8)
    ax2.axvline(cm.NOISE_FLOOR, color="#b2182b", lw=2.2, ls="--", label=f"pre-registered margin δ = +{cm.NOISE_FLOOR:.3f}")
    ax2.scatter(d.values, y, s=90, color=np.where(d.values > 0, "#1a9850", "#d73027"), edgecolor="black", zorder=3)
    cat, _ = load_catalog()
    ax2.set_yticks(y, [f"{cat.at[s, 'name']} {s}" for s in d.index], fontsize=12.5)
    ax2.set_xlabel("B − A, test NSE (5-seed mean per catchment)")
    ax2.set_title(f"B − A per catchment, all 18 shown: B better in {t['n_improved']}/18\n"
                  f"Wilcoxon p = {t['wilcoxon_p']:.3f} (two-sided; B worse)", loc="left")
    ax2.legend(loc="upper left", frameon=True, fontsize=13)
    ax2.grid(axis="x", color="#e5e5e5")

    rows = []
    for m in models:
        rows.append([pretty[m], f"{means[m].nse_test.median():.3f}", f"{means[m].kge_test.median():.3f}",
                     f"{per_seed[m].min():.3f} – {per_seed[m].max():.3f}", "", "", "", ""])
    for (o, b) in [("B", "A"), ("Bs", "A"), ("Bt", "A"), ("B", "Bs"), ("B", "Bt")]:
        t = tests[(o, b)]
        rows.append([f"{pretty[o]} − {pretty[b]}", "", "", "", f"{t['diff_of_medians']:+.3f}",
                     f"{t['median_paired_diff']:+.3f}", f"{t['wilcoxon_p']:.3f}",
                     f"[{t['ci95_median_paired_diff'][0]:+.3f}, {t['ci95_median_paired_diff'][1]:+.3f}]  {verdict[(o, b)]}"])
    cols = ["model /\ncomparison", "median\nNSE", "median\nKGE", "per-seed median\nNSE range", "Δ median\nNSE",
            "median\npaired Δ NSE", "Wilcoxon p\n(two-sided)", "bootstrap 95% CI of median paired Δ;\nresult"]
    axt.axis("off")
    tab = axt.table(cellText=rows, colLabels=cols, loc="center", cellLoc="center",
                    colWidths=[0.13, 0.08, 0.08, 0.13, 0.09, 0.11, 0.1, 0.28])
    tab.auto_set_font_size(False)
    tab.set_fontsize(13.5)
    tab.scale(1, 1.75)
    for (r, c), cell in tab.get_celld().items():
        if r == 0:
            cell.set_text_props(fontweight="bold")
            cell.set_facecolor("#eeeeee")
            cell.set_height(cell.get_height() * 1.9)
        if r == 9 and c == 7:
            cell.set_text_props(fontweight="bold", color="#b2182b")
    fig.suptitle(f"Model comparison on {DATASET_TAG}: median over 18 catchments of 5-seed mean test NSE",
                 fontsize=21, fontweight="bold", y=0.995)
    fig.text(0.5, 0.005, "Median NSE/KGE = median over the 18 of each catchment's 5-seed mean (pre-registered primary "
             "metric). Δ and tests use per-catchment 5-seed means; bootstrap 10,000 resamples of catchments. "
             "δ = 0.021 noise floor from Model A.", ha="center", fontsize=12, color="#333333")
    fig.savefig(OUT / "results_chart.png", dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    tbl = pd.DataFrame(rows, columns=[c.replace("\n", " ") for c in cols])
    tbl.to_csv(OUT / "results_numbers.csv", index=False)
    return {"diffs_vs_comparison_json": diffs,
            "per_seed_medians": {m: [round(v, 4) for v in per_seed[m].values] for m in models},
            "primary_nse": {m: round(float(means[m].nse_test.median()), 4) for m in models},
            "median_kge_of_5seed_means": {m: round(float(means[m].kge_test.median()), 4) for m in models}}


if __name__ == "__main__":
    info = {"catchment_map": catchment_map(), "results_chart": results_chart()}
    (OUT / "slides_check.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))
