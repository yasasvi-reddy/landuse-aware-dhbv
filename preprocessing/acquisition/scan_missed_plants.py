"""Find wastewater plants that may discharge into a basin although their ECHO facility point is outside it.

    python scan_missed_plants.py [STAID ...]     # default: every selected catchment

For each gauge: ECHO permits within PAD_DEG of the basin, POTWs or >= 0.5 MGD, located outside the basin polygon,
whose permitted receiving water (ECHO DFR) mentions the gauge's stream name. Each hit needs manual review (outfall
location vs gauge); confirmed ones go into effluent_fraction.MISSED. Output: docs/phase1/effluent_missed_scan.csv
"""
import io
import re
import sys
import time

import geopandas as gpd
import pandas as pd

from common import CACHE, DOCS, cached_text, get
from effluent_fraction import ECHO_DL, ECHO_FAC, QCOLS, basin, receiving_water

PAD_DEG = 0.1
THROTTLE_S = 10
GENERIC = {"CREEK", "CR", "CK", "RIVER", "R", "NEAR", "NR", "AT", "BELOW", "ABOVE", "BR", "BRANCH", "THE"}


def stream_keyword(staname):
    """Distinctive stream-name token(s) from a USGS station name, e.g. 'ROWLETT' or 'DES PLAINES'."""
    head = re.split(r"\b(?:CREEK|CR|CK|RIVER|R|BRANCH|BR)\b", staname.upper())[0]
    words = [w for w in re.findall(r"[A-Z]+", head) if w not in GENERIC]
    return " ".join(words)


def scan(staid, staname):
    geom = basin(staid)
    w, s, e, n = geom.bounds

    def fetch():
        q = get(ECHO_FAC, params={"output": "JSON", "p_c1lon": w - PAD_DEG, "p_c1lat": s - PAD_DEG,
                                  "p_c2lon": e + PAD_DEG, "p_c2lat": n + PAD_DEG, "p_ptype": "NPD"}
                ).json()["Results"]["QueryID"]
        return get(ECHO_DL, params={"qid": q, "output": "CSV", "qcolumns": QCOLS}).text

    if not (CACHE / "echo_permits_wide" / f"{staid}.csv").exists():
        time.sleep(THROTTLE_S)  # ECHO rate-limits bursts of facility queries (HTTP 429)
    d = pd.read_csv(io.StringIO(cached_text(f"echo_permits_wide/{staid}.csv", fetch)), dtype=str)
    if d.empty:
        return []
    flow = pd.concat([pd.to_numeric(d.get(c), errors="coerce") for c in
                      ("CWPTotalDesignFlowNmbr", "CWPActualAverageFlowNmbr")], axis=1).max(axis=1)
    g = gpd.GeoDataFrame(d, geometry=gpd.points_from_xy(pd.to_numeric(d.FacLong), pd.to_numeric(d.FacLat)),
                         crs="EPSG:4326")
    cand = g[(~g.within(geom)) & ((g.CWPFacilityTypeIndicator == "POTW") | (flow >= 0.5))]
    key = stream_keyword(staname)
    hits = []
    for _, r in cand.iterrows():
        water, huc = receiving_water(r.SourceID)
        name_hit = key and (key in water.upper() or key in str(r.CWPName).upper())
        if name_hit:
            hits.append({"STAID": staid, "keyword": key, "npdes_id": r.SourceID, "name": r.CWPName,
                         "receiving_water": water, "discharge_huc12": huc,
                         "permit_mgd": flow.get(r.name), "last_year_mgd": r.PastCalYrAverageFlow})
    return hits


def main():
    sel = pd.read_csv(DOCS / "selected_catchments.csv", dtype={"STAID": str}).set_index("STAID")
    staids = sys.argv[1:] or list(sel.index)
    rows = [h for s in staids for h in scan(s, sel.at[s, "STANAME"])]
    out = pd.DataFrame(rows)
    out.to_csv(DOCS / "effluent_missed_scan.csv", index=False)
    print(out.to_string(index=False) if len(out) else "no candidates")


if __name__ == "__main__":
    main()
