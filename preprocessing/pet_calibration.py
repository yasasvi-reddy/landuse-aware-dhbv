"""Monthly Hamon PET coefficients per catchment, calibrated to gridMET reference ET (docs/phase2/design.md section 4).

Follows the approach of McCabe et al. (2015, J. Hydrol. 521:389-394, doi:10.1016/j.jhydrol.2014.12.006): a
monthly coefficient C_m such that mean monthly Hamon PET equals a mean monthly reference evaporation. The paper's
own coefficients (109,951 NHM HRUs, calibrated to free-water-surface evaporation) are not publicly released, so the
reference here is gridMET's ASCE Penman-Monteith grass reference ET (Abatzoglou 2013), and the calibration uses the
training period only:

    PET(t) = C_month(t) * HamonBase(t),   HamonBase = Lu et al. (2005) form with KPEC = 1
    C_m    = mean_train(ETo, month m) / mean_train(HamonBase, month m)

gridMET ETo is averaged over the 4 km cells whose centres fall inside the basin (nearest cell if none do).
"""
import io
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import xarray as xr

from definitions import GRIDMET_ETO, GRIDMET_VAR, TRAIN
from pet import hamon_pet

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def gridmet_eto(staid, basin_geom, get):
    """Daily basin-mean gridMET grass reference ET (mm/day) over TRAIN; cached in data/raw/<staid>/gridmet/."""
    path = RAW / staid / "gridmet" / "eto_grass_train.nc"
    if not path.exists():
        w, s, e, n = basin_geom.bounds
        pad = 0.05  # one gridMET cell (~4 km)
        r = get(GRIDMET_ETO, params={"var": GRIDMET_VAR, "north": n + pad, "west": w - pad, "east": e + pad,
                                     "south": s - pad, "time_start": f"{TRAIN[0]}T00:00:00Z",
                                     "time_end": f"{TRAIN[1]}T00:00:00Z", "accept": "netcdf"}, timeout=600)
        if not r.content.startswith(b"CDF"):
            raise RuntimeError(f"gridMET {staid}: unexpected response {r.content[:200]!r}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(r.content)
    with xr.open_dataset(path, engine="netcdf4") as ds:
        da = ds[GRIDMET_VAR].load()
    lon, lat = np.meshgrid(da.lon.values, da.lat.values)
    inside = gpd.GeoSeries(gpd.points_from_xy(lon.ravel(), lat.ravel()), crs="EPSG:4326").within(basin_geom).values
    inside = inside.reshape(lon.shape)
    if not inside.any():  # basin smaller than a cell: use the cell nearest the centroid
        c = basin_geom.centroid
        inside[np.unravel_index(np.argmin((lon - c.x) ** 2 + (lat - c.y) ** 2), lon.shape)] = True
    vals = da.values[:, inside].mean(axis=1)
    return pd.Series(vals, index=pd.to_datetime(da.day.values), name="eto"), int(inside.sum()), path


def monthly_coefficients(weather, eto):
    """C_m (index 1..12) from the training period, plus the monthly means behind it."""
    w = weather.loc[TRAIN[0]:TRAIN[1]]
    base = pd.Series(hamon_pet(w.tmean, w.dayl, kpec=1.0), index=w.index)
    e = eto.loc[TRAIN[0]:TRAIN[1]].reindex(base.index)
    df = pd.DataFrame({"base": base, "eto": e}).dropna()
    m = df.groupby(df.index.month).mean()
    m["coef"] = m.eto / m.base
    m.index.name = "month"
    return m


def apply(weather, coef):
    base = hamon_pet(weather.tmean, weather.dayl, kpec=1.0)
    return base * coef.reindex(weather.index.month).values
