"""Load a preprocessed catchment as named input blocks (docs/phase2/design.md section 8).

    from blocks import load_blocks, model_inputs
    b = load_blocks("02146750")                  # OrderedDict: static, weather, landuse, landuse_lag, target
    x = model_inputs("02146750", model="C")      # only the blocks Model C consumes, plus target

Blocks stay separate (never flattened here), so a new block, such as a future spatial embedding, is one more
group in the file and one more name in definitions.MODEL_BLOCKS.
"""
from collections import OrderedDict
from pathlib import Path

import pandas as pd
import xarray as xr

from definitions import BLOCKS, MODEL_BLOCKS

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"


def _read(path, group):
    # Explicit engine and eager load + close: leaving several lazily opened groups of one file open crashed netCDF4.
    with xr.open_dataset(path, group=group, engine="netcdf4") as ds:
        return ds.load()


def load_blocks(staid, blocks=BLOCKS, as_pandas=True):
    path = PROCESSED / f"{staid}.nc"
    out = OrderedDict()
    for name in blocks:
        ds = _read(path, name)
        if not as_pandas:
            out[name] = ds
        elif name == "static":
            out[name] = ds["value"].to_series()
        else:
            out[name] = ds.to_dataframe()
    return out


def catchment_attrs(staid):
    with xr.open_dataset(PROCESSED / f"{staid}.nc", engine="netcdf4") as ds:
        return dict(ds.attrs)


def model_inputs(staid, model):
    """Blocks for Model A, B or C plus the target, as an ordered dict of named blocks."""
    return load_blocks(staid, MODEL_BLOCKS[model] + ("target",))


def annual(staid):
    return load_blocks(staid, ("annual",))["annual"]


if __name__ == "__main__":
    import sys
    for m in ("A", "B", "C"):
        b = model_inputs(sys.argv[1] if len(sys.argv) > 1 else "02146750", m)
        print(m, {k: (v.shape if isinstance(v, pd.DataFrame) else len(v)) for k, v in b.items()})
