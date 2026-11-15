"""Basin outlines from NHDPlus HR: union of the NHDPlusCatchment polygons upstream of each gauge's snapped flowline.

    python hr_basin.py STAID [STAID ...]

Uses the Phase 1 snap (docs/phase1/topology_hr_pool.csv: HU4, snapped NHDPlusID) and the cached flow table
(data/raw/_nhdplushr/<hu4>/flow.parquet). Upstream flowlines are found by walking NHDPlusFlow in reverse from the
snapped flowline (all upstream paths, including minor divergences). The NHDPlusCatchment polygons of those
flowlines are read from the HU4 geodatabase (zip downloaded once, only that table extracted, zip deleted after) and
dissolved. Output: data/raw/_nhdplushr/<hu4>/basins/<STAID>.geojson, with properties for the polygon area, the sum
of catchment AreaSqKm, the VAA TotDASqKm at the snapped flowline, and catchment counts.
"""
import json
import shutil
import sys
import time
import zipfile
from collections import defaultdict, deque

import geopandas as gpd
import pandas as pd
import pyogrio
import requests

from common import DOCS, RAW, require_space
from nhdplushr_topology import HR_DIR, HR_ZIP


def upstream_ids(flow, start):
    up = defaultdict(list)
    for f, t in zip(flow.FromNHDPID, flow.ToNHDPID):
        if t > 0:
            up[t].append(f)
    seen, q = {start}, deque([start])
    while q:
        for f in up.get(q.popleft(), []):
            if f > 0 and f not in seen:
                seen.add(f)
                q.append(f)
    return seen


def catchment_table(hu4):
    """Extract only the NHDPlusCatchment table (+ spatial index) of an HU4 GDB to a temp folder; return its path."""
    tmp = HR_DIR / hu4 / "_catchment_tmp"
    url = HR_ZIP.format(hu4=hu4)
    zpath = HR_DIR / f"NHDPLUS_H_{hu4}_HU4_GDB.zip"
    size = int(requests.head(url, timeout=60).headers["Content-Length"])
    if not (zpath.exists() and zpath.stat().st_size == size):
        require_space(size, f"NHDPlus HR {hu4} zip ({size / 1e9:.2f} GB, deleted after extraction)")
        t = time.time()
        with requests.get(url, stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(zpath, "wb") as f:
                for chunk in r.iter_content(1 << 22):
                    f.write(chunk)
        print(f"HU4 {hu4}: downloaded {size / 1e9:.2f} GB in {time.time() - t:.0f}s")
    gdb = f"/vsizip/{zpath}/NHDPLUS_H_{hu4}_HU4_GDB.gdb"
    cat = pyogrio.read_dataframe(f"{gdb}/a00000001.gdbtable", read_geometry=False, fid_as_index=True)
    tid = f"a{int(cat.index[cat.Name == 'NHDPlusCatchment'][0]):08x}"
    tmp.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zpath) as z:
        members = [m for m in z.namelist() if m.split("/")[-1].startswith(tid + ".")]
        require_space(sum(z.getinfo(m).file_size for m in members), f"NHDPlus HR {hu4} NHDPlusCatchment table")
        for m in members:
            with z.open(m) as src, open(tmp / m.split("/")[-1], "wb") as dst:
                shutil.copyfileobj(src, dst, 1 << 22)
    return tmp / f"{tid}.gdbtable", zpath, tmp


def build(staids):
    topo = pd.read_csv(DOCS / "topology_hr_pool.csv", dtype={"STAID": str}).set_index("STAID")
    by_hu4 = defaultdict(list)
    for s in staids:
        by_hu4[str(int(topo.at[s, "hu4"])).zfill(4)].append(s)
    for hu4, members in by_hu4.items():
        outdir = HR_DIR / hu4 / "basins"
        todo = [s for s in members if not (outdir / f"{s}.geojson").exists()]
        if not todo:
            continue
        flow = pd.read_parquet(HR_DIR / hu4 / "flow.parquet")
        vaa = pd.read_parquet(HR_DIR / hu4 / "vaa.parquet").set_index("NHDPlusID")
        table, zpath, tmp = catchment_table(hu4)
        outdir.mkdir(parents=True, exist_ok=True)
        for s in todo:
            nid = int(float(topo.at[s, "nhdplusid"]))
            ids = upstream_ids(flow, nid)
            old = gpd.read_file(RAW / s / "basin.geojson").to_crs("EPSG:4326")
            w, so, e, n = old.total_bounds
            pad = 0.1
            c = pyogrio.read_dataframe(table, bbox=(w - pad, so - pad, e + pad, n + pad))
            c = c[c.NHDPlusID.isin(ids)]
            poly = c.to_crs("EPSG:4326").union_all()
            area = gpd.GeoSeries([poly], crs="EPSG:4326").to_crs("EPSG:5070").area.iloc[0] / 1e6
            props = {"staid": s, "hu4": hu4, "snapped_nhdplusid": nid, "n_upstream_flowlines": len(ids),
                     "n_catchments_found": int(len(c)), "polygon_area_km2": round(area, 2),
                     "sum_catchment_areasqkm": round(float(c.AreaSqKm.sum()), 2),
                     "vaa_totdasqkm_at_outlet": round(float(vaa.at[nid, "TotDASqKm"]), 2),
                     "source": "NHDPlus HR (USGS TNM, NHDPLUS_H_%s_HU4_GDB): union of NHDPlusCatchment polygons "
                               "upstream of the snapped outlet flowline via NHDPlusFlow" % hu4}
            gpd.GeoDataFrame([props], geometry=[poly], crs="EPSG:4326").to_file(outdir / f"{s}.geojson",
                                                                                driver="GeoJSON")
            print(json.dumps(props))
        shutil.rmtree(tmp)
        zpath.unlink()


if __name__ == "__main__":
    build(sys.argv[1:])
