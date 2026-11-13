"""Phase 1 screening: build the GAGES-II candidate pool, check data completeness, flag connectivity, rank.

Stages (each cached under data/raw/_screening_cache/, so reruns only fetch what's missing):
  1. Candidate pool from GAGES-II attributes (altered + documented land-use change + usable for HBV).
  2. NLDI basin polygon per candidate (GAGES-II boundary zip is truncated on ScienceBase; see docs/phase1).
  3. USGS NWIS daily discharge completeness over 1985-2023.
  4. Annual NLCD coverage + developed-land change, windowed COG reads of 1985 and 2023 masked to the basin.
  5. Daymet availability over 1985-2023 from the single-pixel API at a point inside the basin.
  6. Connectivity: nested (NLDI upstream navigation) and shared river network (NLDI downstream mainstem).

Outputs: docs/phase1/candidate_pool.csv, docs/phase1/screening_ranked.csv, docs/phase1/candidate_basins.gpkg
"""
import io
import json
from concurrent.futures import ThreadPoolExecutor

import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from shapely.geometry import shape

from common import (CACHE, DAYMET_PIXEL, DOCS, END, NLCD_COG, NLCD_DEVELOPED, NLCD_NODATA, NLDI, NWIS_DV, START,
                    YEARS, cached_text, get, load_gagesii)

# Pool thresholds (documented in docs/phase1/screening_method.md)
MIN_DEV_CHANGE_01_06 = 1.0  # % of basin converted to developed 2001-2006 (GAGES-II NLCD01_06_DEV)
AREA_RANGE_KM2 = (25, 1500)
MIN_FLOWYRS_1990_2009 = 18
MAX_STOR_NOR = 50  # ML/km2 normal dam storage
DM_DISTANCE_KM = 100  # shared-network search distance downstream of each gauge
WORKERS = 8

N_DAYS = (pd.Timestamp(END) - pd.Timestamp(START)).days + 1
N_DAYMET_DAYS = 365 * len(YEARS)  # Daymet drops Dec 31 in leap years


def candidate_pool():
    g = load_gagesii()
    reasons = {
        "non_ref": g.CLASS == "Non-ref",
        "dev_change": g.NLCD01_06_DEV >= MIN_DEV_CHANGE_01_06,
        "area": g.DRAIN_SQKM.between(*AREA_RANGE_KM2),
        "active": g.ACTIVE09 == "yes",
        "record": g.FLOWYRS_1990_2009 >= MIN_FLOWYRS_1990_2009,
        "no_major_dams": g.MAJ_NDAMS_2009 == 0,
        "low_storage": g.STOR_NOR_2009 < MAX_STOR_NOR,
    }
    keep = np.logical_and.reduce(list(reasons.values()))
    funnel, m = [], pd.Series(True, index=g.index)
    for k, v in reasons.items():
        m &= v
        funnel.append((k, int(m.sum())))
    print("pool funnel:", funnel)
    return g[keep].copy(), funnel


# ---- NLDI basin -------------------------------------------------------------------------------------------------
def basin(staid):
    text = cached_text(f"nldi_basin/{staid}.geojson",
                       lambda: get(f"{NLDI}/USGS-{staid}/basin", params={"simplified": "false"}).text)
    fc = json.loads(text)
    return shape(fc["features"][0]["geometry"]) if fc.get("features") else None


# ---- NWIS -------------------------------------------------------------------------------------------------------
def nwis_daily(staid):
    """Daily mean discharge (cfs) and qualifier codes over START-END as a DataFrame indexed by date."""
    text = cached_text(f"nwis_dv/{staid}.rdb", lambda: get(NWIS_DV, params={
        "format": "rdb", "sites": staid, "parameterCd": "00060", "statCd": "00003",
        "startDT": START, "endDT": END, "siteStatus": "all"}).text)
    lines = [ln for ln in text.splitlines() if ln and not ln.startswith("#")]
    if len(lines) < 3:
        return pd.DataFrame(columns=["q_cfs", "cd"])
    df = pd.read_csv(io.StringIO("\n".join([lines[0]] + lines[2:])), sep="\t", dtype=str)
    vcols = [c for c in df.columns if c.endswith("_00060_00003")]
    ccols = [c + "_cd" for c in vcols]
    q = pd.concat([pd.to_numeric(df[c], errors="coerce") for c in vcols], axis=1).bfill(axis=1).iloc[:, 0]
    cd = df[ccols].bfill(axis=1).iloc[:, 0] if ccols else pd.Series("", index=df.index)
    out = pd.DataFrame({"q_cfs": q.values, "cd": cd.values}, index=pd.to_datetime(df["datetime"]))
    return out[~out.index.duplicated()]


def nwis_stats(staid):
    d = nwis_daily(staid)
    valid = d["q_cfs"].dropna()
    full = pd.date_range(START, END)
    present = full.isin(valid.index)
    gaps = np.diff(np.flatnonzero(np.r_[True, present, True])) - 1
    return {
        "nwis_first": valid.index.min().date().isoformat() if len(valid) else None,
        "nwis_last": valid.index.max().date().isoformat() if len(valid) else None,
        "nwis_completeness": len(valid) / N_DAYS,
        "nwis_longest_gap_days": int(gaps.max()) if len(gaps) else N_DAYS,
        "nwis_pct_estimated": float(d.loc[valid.index, "cd"].fillna("").str.contains("e").mean() * 100)
        if len(valid) else np.nan,
    }


# ---- Annual NLCD ------------------------------------------------------------------------------------------------
def nlcd_basin_stats(geom_ll, year):
    """Valid-pixel fraction and % developed inside the basin for one Annual NLCD year (windowed COG read)."""
    with rasterio.open(NLCD_COG.format(year=year)) as src:
        g = gpd.GeoSeries([geom_ll], crs="EPSG:4326").to_crs(src.crs).iloc[0]
        win = from_bounds(*g.bounds, src.transform).round_offsets().round_lengths()
        arr = src.read(1, window=win, boundless=True, fill_value=NLCD_NODATA)
        inside = ~geometry_mask([g], out_shape=arr.shape, transform=src.window_transform(win))
    vals = arr[inside]
    valid = vals != NLCD_NODATA
    return {"valid_frac": valid.mean(), "dev_pct": np.isin(vals[valid], NLCD_DEVELOPED).mean() * 100}


def nlcd_stats(staid, geom):
    def one(year):
        return cached_text(f"nlcd/{staid}_{year}.json", lambda: json.dumps(
            {k: float(v) for k, v in nlcd_basin_stats(geom, year).items()}))
    a, b = json.loads(one(1985)), json.loads(one(2023))
    return {"nlcd_valid_frac": min(a["valid_frac"], b["valid_frac"]),
            "dev_pct_1985": a["dev_pct"], "dev_pct_2023": b["dev_pct"],
            "dev_change_1985_2023": b["dev_pct"] - a["dev_pct"]}


# ---- Daymet -----------------------------------------------------------------------------------------------------
def daymet_stats(staid, geom):
    pt = geom.representative_point()
    text = cached_text(f"daymet_pixel/{staid}.csv", lambda: get(DAYMET_PIXEL, params={
        "lat": round(pt.y, 5), "lon": round(pt.x, 5), "vars": "prcp",
        "start": START, "end": END}).text)
    lines = text.splitlines()
    hdr = next((i for i, ln in enumerate(lines) if ln.startswith("year,yday")), None)
    if hdr is None:
        return {"daymet_completeness": 0.0, "daymet_years": None}
    d = pd.read_csv(io.StringIO("\n".join(lines[hdr:])))
    d = d[d.year.between(YEARS[0], YEARS[-1])].dropna()
    return {"daymet_completeness": len(d) / N_DAYMET_DAYS,
            "daymet_years": f"{int(d.year.min())}-{int(d.year.max())}" if len(d) else None}


# ---- Connectivity -----------------------------------------------------------------------------------------------
def upstream_gauges(staid):
    text = cached_text(f"nldi_ut/{staid}.json", lambda: get(
        f"{NLDI}/USGS-{staid}/navigation/UT/nwissite", params={"distance": 9999}).text)
    return {f["properties"]["identifier"].removeprefix("USGS-") for f in json.loads(text).get("features", [])}


def downstream_comids(staid):
    text = cached_text(f"nldi_dm/{staid}.json", lambda: get(
        f"{NLDI}/USGS-{staid}/navigation/DM/flowlines", params={"distance": DM_DISTANCE_KM}).text)
    return {str(f["properties"]["nhdplus_comid"]) for f in json.loads(text).get("features", [])}


def connectivity(ids, area):
    """Structured connectivity among candidates.

    nested: b's gauge is on a flowline upstream of a's gauge (NLDI UT navigation), i.e. b's basin lies inside a's.
      NLDI returns every site on the same NHD flowline, so two gauges on one flowline each list the other as
      upstream; that tie is broken by drainage area (the larger basin is downstream).
    shared network: not nested, but their downstream mainstems (NLDI DM, DM_DISTANCE_KM) share an NHDPlus flowline,
      i.e. they join the same river within DM_DISTANCE_KM of both gauges.
    nested_group: connected components over nested edges only (the strong relationship).
    network_group: connected components over nested + shared-network edges.
    """
    ids = list(ids)
    with ThreadPoolExecutor(WORKERS) as ex:
        ups = dict(zip(ids, ex.map(upstream_gauges, ids)))
        dms = dict(zip(ids, ex.map(downstream_comids, ids)))
    nested_g, network_g = nx.Graph(), nx.Graph()
    nested_g.add_nodes_from(ids)
    network_g.add_nodes_from(ids)
    rows = {i: {"nested_upstream_candidates": [], "nested_downstream_candidates": [],
                "shared_network_candidates": []} for i in ids}
    for a in ids:
        for b in ids:
            if a == b or b not in ups[a]:
                continue
            if a in ups[b] and area[b] > area[a]:  # same-flowline tie: b is the larger, downstream basin
                continue
            rows[a]["nested_upstream_candidates"].append(b)
            rows[b]["nested_downstream_candidates"].append(a)
            nested_g.add_edge(a, b)
            network_g.add_edge(a, b)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if not nested_g.has_edge(a, b) and dms[a] & dms[b]:
                rows[a]["shared_network_candidates"].append(b)
                rows[b]["shared_network_candidates"].append(a)
                network_g.add_edge(a, b)

    def label(graph, prefix):
        comps = sorted((c for c in nx.connected_components(graph) if len(c) > 1), key=lambda c: (-len(c), min(c)))
        for gid, comp in enumerate(comps):
            for i in comp:
                rows[i][f"{prefix}_group"] = gid
                rows[i][f"{prefix}_group_size"] = len(comp)

    label(nested_g, "nested")
    label(network_g, "network")
    out = pd.DataFrame.from_dict(rows, orient="index")
    for prefix in ("nested", "network"):
        out[f"{prefix}_group"] = out[f"{prefix}_group"].fillna(-1).astype(int)
        out[f"{prefix}_group_size"] = out[f"{prefix}_group_size"].fillna(1).astype(int)
    for c in ("nested_upstream_candidates", "nested_downstream_candidates", "shared_network_candidates"):
        out[c] = out[c].apply(lambda v: ";".join(sorted(set(v))))
    out["is_nested"] = out.nested_group >= 0
    out["is_connected"] = out.network_group >= 0
    return out


# ---- Main -------------------------------------------------------------------------------------------------------
def pmap(fn, items):
    with ThreadPoolExecutor(WORKERS) as ex:
        return list(ex.map(fn, items))


def main():
    DOCS.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    pool, funnel = candidate_pool()
    pool.to_csv(DOCS / "candidate_pool.csv")
    (DOCS / "pool_funnel.json").write_text(json.dumps(funnel, indent=1))
    ids = pool.index.tolist()

    print(f"[1/5] NLDI basins for {len(ids)} candidates")
    geoms = dict(zip(ids, pmap(basin, ids)))
    basins = gpd.GeoDataFrame({"STAID": list(geoms)}, geometry=list(geoms.values()), crs="EPSG:4326")
    basins = basins[basins.geometry.notna()].set_index("STAID")
    basins["nldi_area_km2"] = basins.to_crs("EPSG:5070").area / 1e6
    res = pool.join(basins[["nldi_area_km2"]])
    res["area_ratio_nldi_gages"] = res.nldi_area_km2 / res.DRAIN_SQKM

    print("[2/5] NWIS completeness")
    res = res.join(pd.DataFrame(pmap(nwis_stats, ids), index=ids))

    have_geom = [i for i in ids if geoms.get(i) is not None]
    print(f"[3/5] Annual NLCD 1985/2023 windowed reads for {len(have_geom)} basins")
    res = res.join(pd.DataFrame(pmap(lambda i: nlcd_stats(i, geoms[i]), have_geom), index=have_geom))

    print("[4/5] Daymet single-pixel availability")
    res = res.join(pd.DataFrame(pmap(lambda i: daymet_stats(i, geoms[i]), have_geom), index=have_geom))

    print("[5/5] Connectivity (NLDI UT nwissite + DM flowlines)")
    res = res.join(connectivity(ids, pool.DRAIN_SQKM.to_dict()))

    res["overlap_completeness"] = res[["nwis_completeness", "nlcd_valid_frac", "daymet_completeness"]].min(axis=1)
    res = res.sort_values(["overlap_completeness", "dev_change_1985_2023"], ascending=False)
    res.insert(0, "rank", np.arange(1, len(res) + 1))
    res.index.name = "STAID"
    res.to_csv(DOCS / "screening_ranked.csv", float_format="%.4g")
    basins.join(res[["rank", "STANAME", "nested_group", "network_group"]]).to_file(DOCS / "candidate_basins.gpkg", driver="GPKG")
    print(res[["rank", "STANAME", "DRAIN_SQKM", "overlap_completeness", "nwis_completeness", "dev_change_1985_2023",
               "nested_group", "network_group"]].head(40).to_string())


if __name__ == "__main__":
    main()
