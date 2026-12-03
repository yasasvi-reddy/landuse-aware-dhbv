"""Assemble model-ready arrays from the Phase 2 named blocks (shared by Models A, B, C).

    d = CatchmentData(staids, model="A")
    d.x_phy        [T, B, 3]  raw HBV forcing: prcp (mm/d), tmean (deg C), pet (mm/d)
    d.xc_nn        [T, B, F]  normalized NN inputs: dynamic block variables, then static attributes tiled over time
    d.y            [T, B]     measured streamflow (mm/d); USGS-estimated days are NaN
    d.dates        DatetimeIndex of length T (1980-01-01 .. 2023-12-31)

Normalization statistics come from the TRAINING period only (and, for static attributes, across the training
catchments). They are returned by .stats and saved with each run.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "preprocessing"))
from blocks import load_blocks  # noqa: E402
from definitions import FIT, LANDUSE_TIMING_LAG, MODEL_BLOCKS, NLCD_FIRST_YEAR, TEST, TRAIN, VAL, WARMUP  # noqa: E402

PHYS_VARS = ("prcp", "tmean", "pet")
# NN dynamic inputs per block. Weather follows dPLHBV (P, T, PET); land-use blocks are added for Models B and C.
NN_DYNAMIC = {
    "weather": ("prcp", "tmean", "pet"),
    "landuse": ("pct_urban", "pct_developed_open", "pct_agriculture", "pct_forest", "pct_wetland_water", "pct_other"),
    "landuse_lag": ("change_3yr_urban", "change_3yr_developed_open", "change_3yr_agriculture", "change_3yr_forest",
                    "change_3yr_wetland_water", "change_3yr_other", "change_magnitude_3yr",
                    "years_since_major_transition", "transition_censored"),
}
# Skewed, non-negative rainfall-like variables get hydroDL's log-sqrt transform before z-scoring.
LOG_SQRT = {"prcp", "pet"}
# Shuffled controls (docs/phase4/analysis_plan.md): same blocks as the base model, but each catchment's annual
# land-use rows are permuted across years in memory (the frozen files are not touched).
SHUFFLED = {"Bs": "B"}
SHUFFLE_SEED_BASE = 20261115  # permutation seed = base + catchment index in the main comparison set
# Time-index control (docs/phase4/followup_plan.md): same blocks and width as the base model, but the six land-use
# inputs are all replaced by one catchment-independent calendar-year ramp: on every day of calendar year c, the year of
# the NLCD layer that feeds the land-use block that day, max(c - LANDUSE_TIMING_LAG, NLCD_FIRST_YEAR). It is z-scored
# with training-period statistics like any other dynamic input.
TIME_RAMP = {"Bt": "B"}
# Model S (docs/phase4/preregistration/item9_structured_fc_k0_scaling.md): Model A's LSTM inputs, plus land-use
# covariates that do NOT enter the LSTM. They are appended as the last columns of xc_nn and only shift the FC and K0
# outputs (models/dhbv.py LandUseScaledLstm). Covariates are raw fractions minus each catchment's mean over the
# reference period (the fit period, training data only). "Ss" is the shuffled control (same permutation seeds as Bs).
SCALED = {"S": False, "Ss": True}          # model -> shuffled?
SCALING_VARS = ("pct_urban", "pct_developed_open")
LANDUSE_REFERENCE_PERIOD = FIT


# Frozen dataset in force. dataset-v1 (docs/phase3/DATA_FREEZE.md; files kept in data/processed_v1/) had no land-use
# timing lag and is superseded for land-use models; dataset-v2 applies the NLCD(c-1) rule
# (docs/phase4/dataset-v2/DATA_FREEZE.md).
DATASET_TAG = "dataset-v2"
MANIFEST = ROOT / "docs" / "phase4" / "dataset-v2" / "dataset_manifest.csv"


def verify_frozen_dataset():
    """Raise if any processed NetCDF differs from the frozen manifest (docs/phase3/DATA_FREEZE.md)."""
    import hashlib
    m = pd.read_csv(MANIFEST)
    bad = [r.file for r in m.itertuples()
           if not (ROOT / r.file).exists() or hashlib.sha256((ROOT / r.file).read_bytes()).hexdigest() != r.sha256]
    if bad:
        raise RuntimeError(f"processed data differ from the frozen {DATASET_TAG} manifest: {bad}. "
                           "Changes need explicit approval and invalidate earlier model results.")
    return DATASET_TAG


def main_comparison_staids():
    sel = pd.read_csv(ROOT / "docs" / "phase1" / "selected_catchments.csv", dtype={"STAID": str})
    return sel.loc[sel.main_comparison.astype(bool), "STAID"].tolist()


def _shuffle_years(lu, seed):
    """Permute a daily, year-constant land-use block across calendar years (all years, incl. backfilled 1980-84)."""
    yearly = lu.groupby(lu.index.year).first()
    years = yearly.index.to_numpy()
    src = years[np.random.default_rng(seed).permutation(len(years))]
    mapping = dict(zip(years, src))
    out = yearly.loc[[mapping[y] for y in lu.index.year]]
    out.index = lu.index
    return out, [int(y) for y in src]


def _transform(name, x):
    return np.log10(np.sqrt(np.clip(x, 0, None)) + 0.1) if name in LOG_SQRT else x


class CatchmentData:
    def __init__(self, staids, model, stats=None, train_period=TRAIN):
        self.staids = list(staids)
        self.model = model
        blocks = MODEL_BLOCKS["A" if model in SCALED else SHUFFLED.get(model, TIME_RAMP.get(model, model))]
        extra = ("landuse",) if model in SCALED else ()
        loaded = {s: load_blocks(s, blocks + extra + ("target",)) for s in self.staids}
        self.permutations = {}
        self.n_scaling_covariates = 0
        if model in SHUFFLED or SCALED.get(model, False):
            main = main_comparison_staids()
            for s in self.staids:
                seed = SHUFFLE_SEED_BASE + main.index(s)
                loaded[s]["landuse"], order = _shuffle_years(loaded[s]["landuse"], seed)
                self.permutations[s] = {"seed": seed, "source_year_for_1980_onward": order}
        self.dates = loaded[self.staids[0]]["weather"].index
        train = (self.dates >= train_period[0]) & (self.dates <= train_period[1])

        self.x_phy = np.stack([loaded[s]["weather"][list(PHYS_VARS)].to_numpy() for s in self.staids], axis=1)
        self.y = np.stack([loaded[s]["target"]["q_mm_measured"].to_numpy() for s in self.staids], axis=1)

        dyn_names, dyn = [], []
        for b in blocks:
            if b == "static":
                continue
            if b == "landuse" and model in TIME_RAMP:
                ramp = np.maximum(self.dates.year.to_numpy() - LANDUSE_TIMING_LAG, NLCD_FIRST_YEAR).astype(float)
                for v in NN_DYNAMIC[b]:
                    dyn_names.append(f"year_ramp_for_{v}")
                    dyn.append(np.repeat(ramp[:, None], len(self.staids), axis=1))
                continue
            for v in NN_DYNAMIC[b]:
                dyn_names.append(v)
                dyn.append(np.stack([_transform(v, loaded[s][b][v].to_numpy()) for s in self.staids], axis=1))
        dyn = np.stack(dyn, axis=-1)                                     # [T, B, Fd]
        static = pd.DataFrame({s: loaded[s]["static"] for s in self.staids}).T  # [B, Fs]
        self.dyn_names, self.static_names = dyn_names, list(static.columns)

        if stats is None:
            dtr = dyn[train]
            stats = {"dynamic": {n: [float(np.nanmean(dtr[..., i])), float(np.nanstd(dtr[..., i]))]
                                 for i, n in enumerate(dyn_names)},
                     "static": {n: [float(static[n].mean()), float(static[n].std(ddof=0))] for n in static.columns},
                     "train_staids": self.staids, "train_period": list(train_period)}
        self.stats = stats

        def z(x, mu_sd):
            mu, sd = mu_sd
            return (x - mu) / (sd if sd > 1e-12 else 1.0)

        dyn_n = np.stack([z(dyn[..., i], stats["dynamic"][n]) for i, n in enumerate(dyn_names)], axis=-1)
        st_n = np.stack([z(static[n].to_numpy(), stats["static"][n]) for n in self.static_names], axis=-1)
        st_n = np.broadcast_to(st_n[None], (len(self.dates),) + st_n.shape)
        self.xc_nn = np.nan_to_num(np.concatenate([dyn_n, st_n], axis=-1)).astype(np.float32)
        if model in SCALED:
            self._append_scaling_covariates(loaded)
        self.x_phy = self.x_phy.astype(np.float32)
        self.y = self.y.astype(np.float32)

    def _append_scaling_covariates(self, loaded):
        """Model S: append (fraction - reference) for SCALING_VARS as the last columns of xc_nn (not normalized)."""
        ref_mask = (self.dates >= LANDUSE_REFERENCE_PERIOD[0]) & (self.dates <= LANDUSE_REFERENCE_PERIOD[1])
        if "landuse_reference" not in self.stats:
            self.stats["landuse_reference"] = {
                s: {v: float(loaded[s]["landuse"][v].to_numpy()[ref_mask].mean() / 100) for v in SCALING_VARS}
                for s in self.staids}
            self.stats["landuse_reference_period"] = list(LANDUSE_REFERENCE_PERIOD)
        ref = self.stats["landuse_reference"]
        cov = np.stack([np.stack([loaded[s]["landuse"][v].to_numpy() / 100 - ref[s][v] for s in self.staids], axis=1)
                        for v in SCALING_VARS], axis=-1).astype(np.float32)          # [T, B, 2]
        self.scaling_names = [f"{v}_minus_reference" for v in SCALING_VARS]
        self.n_scaling_covariates = cov.shape[-1]
        self.xc_nn = np.concatenate([self.xc_nn, cov], axis=-1)

    def idx(self, date):
        return int(self.dates.get_loc(pd.Timestamp(date)))

    @property
    def n_inputs(self):
        return self.xc_nn.shape[-1]

    def save_stats(self, path):
        Path(path).write_text(json.dumps(self.stats, indent=1))


PERIODS = {"warmup": WARMUP, "train": TRAIN, "test": TEST}
# Validation protocol (docs/phase4/followup_plan.md): "train" is the fit period; "val" the validation period.
PERIODS_VALIDATION = {"warmup": WARMUP, "train": FIT, "val": VAL}
