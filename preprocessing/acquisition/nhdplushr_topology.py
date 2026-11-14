"""Gauge-to-gauge topology from NHDPlus HR (independent of the NLDI / NHDPlus V2 flags used in screening).

    python nhdplushr_topology.py --gauges 02146750,02146600,... [--out docs/phase1/topology_hr_selected.csv]

For each gauge:
  1. HU4 = first 4 digits of the gauge's NHD reachcode (from NLDI). Only those HU4 NHDPlus HR geodatabases are
     used. Each HU4 zip is downloaded once (after a disk-space check); the flow table, the VAA columns we need, and
     flowlines within ~2 km of every screening-pool gauge in that HU4 are cached to data/raw/_nhdplushr/<hu4>/,
     and the zip is deleted. Only NHDFlowline's table files are unzipped, briefly, for indexed spatial queries.
     (Reading the zip remotely through /vsizip//vsicurl/ took >40 min for one HU4 because GDAL fetches the large
     tables in 16-64 KB ranges.)
  2. Snap: among HR flowlines within SNAP_RADIUS_M of the GAGES-II gauge coordinate, take the one whose total
     drainage area (VAA TotDASqKm) best matches GAGES-II DRAIN_SQKM; record snap distance and area ratio.
  3. Trace downstream through NHDPlusFlow (FromNHDPID -> ToNHDPID; at divergences follow the main path, the
     ToNHDPID whose HydroSeq equals the current flowline's DnHydroSeq) until the network ends or leaves the HU4.
     The first other gauge met on the path is the direct downstream neighbour. Gauges on the same flowline are
     ordered by drainage area.

Terminology: HR's NHDPlusID / NHDPlusFlow(FromNHDPID, ToNHDPID) are the HR counterparts of NHDPlus V2's
COMID / PlusFlow(FromComID, ToComID).
"""
import argparse
import json
import os
import shutil
import time
import zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import requests
from shapely.geometry import Point

from common import DOCS, NLDI, RAW, cached_text, get, load_gagesii, require_space

HR_ZIP = ("https://prd-tnm.s3.amazonaws.com/StagedProducts/Hydrography/NHDPlusHR/Beta/GDB/"
          "NHDPLUS_H_{hu4}_HU4_GDB.zip")
HR_DIR = RAW / "_nhdplushr"
SNAP_RADIUS_M = 500
CLIP_DEG = 0.02  # flowlines kept within ~2 km of each pool gauge
MAX_STEPS = 200_000


WBD_HU4 = "https://hydro.nationalmap.gov/arcgis/rest/services/wbd/MapServer/2/query"


def gauge_hu4(staid):
    """HU4 from the gauge's NHD reachcode (NLDI); if NLDI has none, the WBD HU4 polygon containing the gauge."""
    site = json.loads(cached_text(f"nldi_site/{staid}.json", lambda: get(f"{NLDI}/USGS-{staid}").text))
    reach = (site.get("features") or [{}])[0].get("properties", {}).get("reachcode")
    if reach:
        return reach[:4]
    g = load_gagesii().loc[staid]
    wbd = json.loads(cached_text(f"wbd_hu4/{staid}.json", lambda: get(WBD_HU4, params={
        "geometry": f"{g.LNG_GAGE},{g.LAT_GAGE}", "geometryType": "esriGeometryPoint", "inSR": 4326,
        "spatialRel": "esriSpatialRelIntersects", "outFields": "huc4", "returnGeometry": "false",
        "f": "json"}).text))
    return wbd["features"][0]["attributes"]["huc4"]


def pool_gauges_in(hu4):
    pool = pd.read_csv(DOCS / "candidate_pool.csv", dtype={"STAID": str}).set_index("STAID")
    return [s for s in pool.index if gauge_hu4(s) == hu4]


def prepare_hu4(hu4, gauges):
    """Download the HU4 zip, cache flow/VAA/clipped flowlines for `gauges`, delete the zip. Returns timings."""
    out = HR_DIR / hu4
    if (out / "flowlines_near_gauges.gpkg").exists():
        return {}
    out.mkdir(parents=True, exist_ok=True)
    url = HR_ZIP.format(hu4=hu4)
    size = int(requests.head(url, timeout=60).headers["Content-Length"])
    require_space(size, f"NHDPlus HR {hu4} zip ({size / 1e9:.2f} GB, deleted after extraction)")
    zpath = HR_DIR / f"NHDPLUS_H_{hu4}_HU4_GDB.zip"
    t = time.time()
    if not (zpath.exists() and zpath.stat().st_size == size):  # reuse a complete zip from an interrupted run
        with requests.get(url, stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(zpath, "wb") as f:
                for chunk in r.iter_content(1 << 22):
                    f.write(chunk)
    t_dl = time.time() - t
    t = time.time()
    gdb = f"/vsizip/{zpath}/NHDPLUS_H_{hu4}_HU4_GDB.gdb"
    if not (out / "flow.parquet").exists():
        pyogrio.read_dataframe(gdb, layer="NHDPlusFlow", columns=["FromNHDPID", "ToNHDPID"],
                               read_geometry=False).to_parquet(out / "flow.parquet")
    if not (out / "vaa.parquet").exists():
        pyogrio.read_dataframe(gdb, layer="NHDPlusFlowlineVAA", read_geometry=False,
                               columns=["NHDPlusID", "TotDASqKm", "HydroSeq", "DnHydroSeq", "PathLength"]
                               ).to_parquet(out / "vaa.parquet")
    # Spatial queries against a table inside a zip re-decompress the whole table each time, and one pass over a
    # large HU4's flowlines exhausts memory, so extract only NHDFlowline's files (table + .spx spatial index) and
    # query them per gauge. The table's file id comes from the geodatabase system catalog (a00000001).
    catalog = pyogrio.read_dataframe(f"{gdb}/a00000001.gdbtable", read_geometry=False, fid_as_index=True)
    table_id = f"a{int(catalog.index[catalog.Name == 'NHDFlowline'][0]):08x}"
    tmp = out / "_flowline_tmp"
    tmp.mkdir(exist_ok=True)
    with zipfile.ZipFile(zpath) as z:
        members = [m for m in z.namelist() if m.split("/")[-1].startswith(table_id + ".")]
        require_space(sum(z.getinfo(m).file_size for m in members), f"NHDPlus HR {hu4} NHDFlowline table")
        for m in members:
            with z.open(m) as src, open(tmp / m.split("/")[-1], "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 22)
    g = load_gagesii().loc[gauges]
    parts = [pyogrio.read_dataframe(tmp / f"{table_id}.gdbtable", columns=["NHDPlusID", "GNIS_Name", "FType"],
                                    bbox=(x - CLIP_DEG, y - CLIP_DEG, x + CLIP_DEG, y + CLIP_DEG))
             for x, y in zip(g.LNG_GAGE, g.LAT_GAGE)]
    fl = gpd.GeoDataFrame(pd.concat(parts).drop_duplicates("NHDPlusID"), geometry="geometry", crs=parts[0].crs)
    fl.to_file(out / "flowlines_near_gauges.gpkg", driver="GPKG")
    shutil.rmtree(tmp)
    (out / "gauges_clipped.json").write_text(json.dumps(sorted(gauges)))
    t_ex = time.time() - t
    zpath.unlink()
    return {"download_s": round(t_dl), "extract_s": round(t_ex), "zip_gb": round(size / 1e9, 2)}


class HU4Network:
    def __init__(self, hu4):
        self.hu4 = hu4
        d = HR_DIR / hu4
        t = time.time()
        flow = pd.read_parquet(d / "flow.parquet")
        vaa = pd.read_parquet(d / "vaa.parquet")
        self.vaa = vaa.set_index("NHDPlusID")
        self.hs_to_id = dict(zip(vaa.HydroSeq, vaa.NHDPlusID))
        self.down = flow[flow.ToNHDPID > 0].groupby("FromNHDPID").ToNHDPID.apply(list).to_dict()
        self.flowlines = gpd.read_file(d / "flowlines_near_gauges.gpkg").to_crs("EPSG:5070")
        self.load_s = time.time() - t

    def snap(self, lon, lat, area_km2):
        p = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4326").to_crs("EPSG:5070").iloc[0]
        fl = self.flowlines[self.flowlines.intersects(p.buffer(SNAP_RADIUS_M))].copy()
        if fl.empty:
            return None
        fl["dist_m"] = fl.distance(p)
        fl = fl.join(self.vaa[["TotDASqKm"]], on="NHDPlusID")
        fl = fl[fl.TotDASqKm > 0]
        if fl.empty:
            return None
        fl["area_ratio"] = fl.TotDASqKm / area_km2
        fl["score"] = np.abs(np.log(fl.area_ratio)) + fl.dist_m / SNAP_RADIUS_M * 0.1
        best = fl.sort_values("score").iloc[0]
        return {"nhdplusid": int(best.NHDPlusID), "snap_dist_m": round(float(best.dist_m), 1),
                "hr_totda_km2": round(float(best.TotDASqKm), 1), "hr_area_ratio": round(float(best.area_ratio), 3),
                "gnis_name": best.GNIS_Name}



class CombinedNetwork:
    """Flow tables of several HU4s joined, so traces cross HU4 boundaries (NHDPlusIDs are globally unique;
    HydroSeq is only unique within a VPU, so divergence resolution uses the HU4 the flowline belongs to)."""

    def __init__(self, nets):
        self.down, self.home = {}, {}
        for net in nets.values():
            self.down.update(net.down)
            self.home.update(dict.fromkeys(net.vaa.index, net))
        self.path_length = pd.concat([n.vaa.PathLength for n in nets.values()])
        self.path_length = self.path_length[~self.path_length.index.duplicated()]

    def downstream_path(self, nid):
        """Flowline ids from nid (exclusive) to the end of the loaded network, following the main path."""
        path, cur = [], nid
        for _ in range(MAX_STEPS):
            nxt = self.down.get(cur)
            if not nxt:
                break
            if len(nxt) > 1:
                net = self.home.get(cur)
                main = net.hs_to_id.get(net.vaa.at[cur, "DnHydroSeq"]) if net is not None else None
                cur = main if main in nxt else nxt[0]
            else:
                cur = nxt[0]
            path.append(cur)
        return path


def trace(gauges):
    g = load_gagesii()
    t0 = time.time()
    hu4s = {s: gauge_hu4(s) for s in gauges}
    snaps, nets, path_km = {}, {}, {}
    for hu4 in sorted(set(hu4s.values())):
        members = [s for s in gauges if hu4s[s] == hu4]
        clip_for = sorted(set(pool_gauges_in(hu4)) | set(members))
        timing = prepare_hu4(hu4, clip_for)
        if timing:
            print(f"HU4 {hu4}: downloaded {timing['zip_gb']} GB in {timing['download_s']}s, "
                  f"extracted in {timing['extract_s']}s (clipped around {len(clip_for)} pool gauges), zip deleted")
        net = HU4Network(hu4)
        print(f"HU4 {hu4}: loaded flow/VAA tables in {net.load_s:.0f}s ({len(net.vaa):,} flowlines), "
              f"{len(members)} gauges")
        nets[hu4] = net
        for s in members:
            r = net.snap(g.at[s, "LNG_GAGE"], g.at[s, "LAT_GAGE"], g.at[s, "DRAIN_SQKM"])
            snaps[s] = {"hu4": hu4, **(r or {"nhdplusid": None})}

    net = CombinedNetwork(nets)
    snapped = {o: snaps[o]["nhdplusid"] for o in gauges if snaps[o].get("nhdplusid")}
    rows = []
    for s in gauges:
        sn = snaps[s]
        row = {"STAID": s, **sn, "hr_downstream_gauge": "", "hr_path_km": np.nan, "hr_all_downstream_gauges": "",
               "trace_note": ""}
        if s not in snapped:
            row["trace_note"] = "no HR flowline within snap radius"
            rows.append(row)
            continue
        # Gauges on the same flowline: the one with more drainage area is downstream.
        same_line = sorted((o for o, n in snapped.items() if o != s and n == snapped[s]
                            and g.at[o, "DRAIN_SQKM"] > g.at[s, "DRAIN_SQKM"]), key=lambda o: g.at[o, "DRAIN_SQKM"])
        path = net.downstream_path(snapped[s])
        by_id = {}
        for o, n in snapped.items():
            if o != s and n != snapped[s]:
                by_id.setdefault(n, []).append(o)
        hits = same_line + [o for n in path if n in by_id
                            for o in sorted(by_id[n], key=lambda o: g.at[o, "DRAIN_SQKM"])]
        if hits:
            first = hits[0]
            km = 0.0 if first in same_line else float(net.path_length.get(snapped[s], np.nan)
                                                      - net.path_length.get(snapped[first], np.nan))
            row.update(hr_downstream_gauge=first, hr_path_km=round(km, 1),
                       hr_all_downstream_gauges=";".join(hits),
                       trace_note="same HR flowline" if first in same_line else "")
        row["trace_steps"] = len(path)
        row["trace_end_hu4"] = net.home[path[-1]].hu4 if path and path[-1] in net.home else ""
        rows.append(row)
    out = pd.DataFrame(rows).set_index("STAID")
    out.attrs["elapsed_s"] = time.time() - t0
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gauges", required=True)
    ap.add_argument("--out", default=str(DOCS / "topology_hr_selected.csv"))
    a = ap.parse_args()
    gauges = a.gauges.split(",")
    res = trace(gauges)
    res.to_csv(a.out)
    print(res.drop(columns=["gnis_name"], errors="ignore").to_string())
    print(f"elapsed {res.attrs['elapsed_s']:.0f}s for {len(gauges)} gauges")


if __name__ == "__main__":
    main()
