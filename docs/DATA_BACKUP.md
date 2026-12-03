# Data backup and restore

`data/` is not in git. A backup of the data files is attached to the private repo's releases (created 2026-12-02,
approved 2026-12-02).

| Release (tag) | Asset | Contents | Size | SHA-256 |
|---|---|---|---|---|
| `dataset-v2` | `dataset-v2.tar.gz` | `data/processed/*.nc` (21 files) + `docs/phase4/dataset-v2/dataset_manifest.csv` | 10.2 MB | `488a45de8bb42e955cd67beb186d1d2167a0f58d1018427fa087a3dff05168a8` |
| `dataset-v2` | `raw.tar.gz` | `data/raw/` without `_screening_cache` (basin outlines incl. NHDPlus HR rebuilds, NWIS, Daymet, gridMET, NLCD clips, GAGES-II, NHDPlus HR caches, rejected candidates, basemap) | 360 MB | `032965812be7d1a2e2702b6e67e02ef2cb8453399a212bfd46463f1d075de505` |
| `dataset-v1` | `dataset-v1.tar.gz` | `data/processed_v1/*.nc` (21 files, superseded v1) + `docs/phase3/dataset_manifest.csv` | 10.2 MB | `23c9090c7c87ef4f9fba425b9a21f0413040b30a3d9a0f599303d12f69e0f031` |

Each release also carries `SHA256SUMS`.

## Why the backup matters

- **Rebuilding from `data/raw` is fast and deterministic:** `python preprocessing/build_dataset.py`.
- **Re-downloading from the public sources would probably not reproduce the frozen hashes.** NWIS approvals and
  estimated-day qualifiers get revised, and Daymet and Annual NLCD release new versions.
- **So `raw.tar.gz` is what makes an exact rebuild possible.**

## Restore and verify (run from the repo root)

```bash
mkdir -p restore && cd restore
gh release download dataset-v2 --repo yasasvi-reddy/landuse-aware-dhbv
gh release download dataset-v1 --repo yasasvi-reddy/landuse-aware-dhbv --pattern 'dataset-v1.tar.gz'
shasum -a 256 -c SHA256SUMS                     # all three archives must report OK
tar -xzf dataset-v2.tar.gz && tar -xzf dataset-v1.tar.gz && tar -xzf raw.tar.gz
cd ..
python preprocessing/verify_restore.py restore/data/processed    docs/phase4/dataset-v2/dataset_manifest.csv
python preprocessing/verify_restore.py restore/data/processed_v1 docs/phase3/dataset_manifest.csv
# then move restore/data/{processed,processed_v1,raw} into data/
```

`models/data.py` `verify_frozen_dataset()` checks `data/processed` against the v2 manifest again before any
training.

**Restore test, 2026-12-02:**

- **Downloaded** from GitHub into a scratch directory; all three SHA-256 checksums OK.
- **Processed files:** both datasets verified file by file against their manifests (21/21 each).
- **Raw data:** every file is byte-identical to the local `data/raw`.

## Licensing and sharing

- **Public domain:** USGS data (NWIS, Annual NLCD, NHDPlus HR, GAGES-II), EPA ECHO and Census boundaries.
- **Free with citation requested:** Daymet (ORNL DAAC) and gridMET (University of Idaho). Check their exact terms
  before any public release.
- **The assets are in a private repository.** Making them public needs a separate decision.
