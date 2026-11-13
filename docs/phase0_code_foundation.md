# Phase 0: Code foundation

Date: 2026-11-13. Machine: Apple M1 (arm64), macOS 14, Python 3.10, torch 2.11 (no CUDA, MPS available).

**Decision: build on dMG (`dmg` 1.5.1 + `hydrodl2` 1.4.0).** It runs forward and backward on CPU and MPS without
modification. dPLHBVrelease does not run on this machine as published. The hand-rolled fallback is not needed.

## 1. How the parameterization network (gA) works in dPLHBVrelease

Source: `hydroDL-dev/hydroDL/model/rnn.py` and `train.py`, plus `example/dPLHBV/traindPLHBV.py`
(commit `6b99377`, 2025-10-13).

**The network.** gA is `CudnnLstmModel` (rnn.py:352): a linear layer + ReLU, one LSTM layer (hidden 256 in the
paper config, DropConnect-style weight dropout 0.5), then a linear output layer. It is wrapped by
`MultiInv_HBVModel` (static parameters, rnn.py:1272), `MultiInv_HBVTDModel` (some dynamic parameters, rnn.py:1784),
and the newer `dHBVModel` (rnn.py:1855), which loads HBV 1.0 or HBV 1.1p.

**Inputs.** Two separate tensors go into the model:

- `x`, the HBV forcing, unnormalized: precipitation (mm/d), mean temperature (C), PET (mm/d, Hargreaves; supplied
  as a separate file from the Zenodo release). Shape `[time, basin, 3]`.
- `z`, the gA input: normalized precipitation, temperature and PET, concatenated with 35 normalized static CAMELS
  attributes (climate, topography, land cover such as `frac_forest`, `lai_max`, `dom_land_cover`, soils, geology).

**How they're concatenated.** The attributes are tiled along the time axis so every day carries the same attribute
vector, and then concatenated with the daily forcing on the feature axis: `[time, basin, 3 + 35]`. This happens in
`train.selectSubset(..., c=attrs)` (train.py:383-394) during training and with `np.concatenate` in the test
scripts. There is no separate static pathway: attributes enter the LSTM exactly like a dynamic input that never
changes.

**From LSTM output to HBV parameters.** The LSTM emits one vector per time step, of size
`nfea * nmul + 2` (12 HBV parameters × 16 parallel components + 2 routing parameters). Each value goes through a
sigmoid to [0, 1] and is then linearly scaled to its physical range inside HBV (for example, FC to [50, 1000] mm,
BETA to [1, 6]).

- **Static mode (`MultiInv_HBVModel`, Feng et al. 2022 WRR baseline):** only the **last time step** of the LSTM
  output is used (`Gen[-1, :, :]`, rnn.py:1316). Parameters are constant over the whole simulation window. In
  testing, gA is run over a historical "inversion" window and its final output fixes the parameters for the test
  period.
- **Dynamic mode (`MultiInv_HBVTDModel` / `dHBVModel`):** the full LSTM output sequence is used. Parameters listed
  in `tdlst` (default `[1, 13]`: BETA and the added ET-shape parameter BETAET) are **re-estimated every day**. All
  others are taken from one time step (`staind = -1`, the last), so they stay constant. Routing parameters are
  always static (last step).

**HBV itself** (`HBVMul`, rnn.py:903) has snow, soil moisture, and upper and lower groundwater boxes, run as 16
parallel components that are averaged, followed by gamma unit-hydrograph routing. The first 365 days of each window
are a no-gradient warm-up for the states.

## 2. dPLHBVrelease smoke test: does not run on CPU or MPS as published

Script: `experiments/phase0_smoke/smoke_dplhbv_asis.py`. Failures, in order:

1. `import hydroDL` needs `statsmodels` (used only by plotting). I stubbed it in the test.
2. **Fatal:** `CudnnLstm.__init__` calls `self.cuda()` unconditionally (rnn.py:255), so the model can't even be
   built: `AssertionError: Torch not compiled with CUDA enabled`.
3. Behind that are two more problems: the LSTM forward pass calls `torch._cudnn_rnn`, a CUDA-only kernel
   (rnn.py:317-322), and every HBV state and output buffer is created with a hard-coded `.cuda()` (rnn.py:947-993 and
   in HydroModels/*.py).
4. The training script also calls `torch.cuda.set_device(0)` and expects CAMELS plus Hargreaves PET from Zenodo.

Diagnostic only (`smoke_dplhbv_shimmed.py`): with a runtime shim that makes `.cuda()` a no-op and swaps
`torch._cudnn_rnn` for the portable `torch._VF.lstm`, all four variants (static, TD, dHBV 1.0, dHBV 1.1p) complete
a forward and backward pass with finite gradients. The model code is sound and the CUDA lock-in is the only
blocker. Still, building on a monkey-patched, legacy codebase isn't worth it when dMG exists.

## 3. dMG smoke test: works without patches

Script: `experiments/phase0_smoke/smoke_dmg.py`, run with `.venv/bin/python`.

```
[static params on cpu]        streamflow (60, 4, 1), all grads finite: True, 0.1s
[dynamic BETA+BETAET on cpu]  streamflow (60, 4, 1), all grads finite: True, 0.0s
[static params on mps]        streamflow (60, 4, 1), all grads finite: True, 5.3s (first-call MPS init)
[dynamic BETA+BETAET on mps]  streamflow (60, 4, 1), all grads finite: True, 0.2s
```

Setup: 4 dummy basins, 30-day warm-up plus 60 days, 4 components, hidden size 32. No code changes. The only
friction was dependencies: `import dmg` pulls in `geopandas`, `pydantic`, `hydra-core`, `xarray` and `zarr` at
import time, even for the model classes alone.

**How dMG differs from dPLHBVrelease:**

- The LSTM is device-aware. `dmg.models.neural_networks.LstmModel` uses a portable PyTorch LSTM, and the cuDNN
  version is used only on GPU.
- HBV is `hydrodl2.models.hbv.Hbv`, with the same equations, parameter ranges and routing as `HBVMul` but with a
  configurable `device`. Dynamic parameters are named rather than indexed
  (`config["dynamic_params"]["Hbv"] = ["parBETA", "parBETAET"]`). The static/dynamic rule is the same: static
  parameters come from the last LSTM time step.
- The gA input is built the same way: `ms_hydro_loader.py:287` concatenates normalized dynamic inputs with
  time-tiled normalized attributes into `xc_nn_norm`. `DplModel.forward` then takes a dict
  (`x_phy`, `xc_nn_norm`), so we can build that dict from our own named input blocks without using dMG's
  CAMELS-oriented, hydra-configured loaders.

## 4. Dynamic parameters for Models A, B and C

In **static-parameter** δHBV, only the LSTM's final time step sets the parameters, and they're held constant for
the whole window. Adding annual land use as a dynamic gA input would then influence the parameters only through
the land-use value at the end of the inversion window, and the parameters still couldn't change within a
simulation. Land-use change during the test period would have essentially no route into the model.

For "dynamic land use → parameters → streamflow" to be testable, all three models use the **dynamic-parameter**
δHBV. Model B is then really "same architecture, wider input".

**Decision (2026-11-13): FC and K0 are dynamic in Models A, B and C. All other HBV parameters and routing stay
static.** This departs from the published defaults (BETA and BETAET), so Model A is "Feng et al. 2022 dynamic-parameter
δHBV with FC/K0 as the dynamic set", not a verbatim reproduction.

- Rationale: these two parameters have the most direct physical link to land-use change. Impervious cover reduces
  infiltration and storage capacity (FC, field capacity of the soil box) and speeds up fast-runoff generation
  (K0, recession coefficient of the near-surface upper-zone outflow above UZL).
- Deliberately excluded: LP and PERC. Keeping the dynamic set fixed and identical across A, B and C keeps the
  comparison apples-to-apples; only the gA input width changes.
- dMG config: `config["dynamic_params"]["Hbv"] = ["parFC", "parK0"]`. Verified with `smoke_dmg.py`: forward and
  backward passes complete on CPU and MPS, and only FC and K0 vary over time in the descaled parameters while the
  other 10 stay constant.
- Because BETAET isn't dynamic, HBV runs in its original 12-parameter form, without the ET-shape parameter.

## 5. Hand-rolled fallback

Not needed. dMG met the Phase 0 milestone. If dMG later blocks us (for example, a dependency conflict), the
fallback is to vendor `hydrodl2/models/hbv/hbv.py` (one ~600-line, device-aware file with only torch and numpy as
dependencies) plus a ~50-line LSTM, rather than re-deriving HBV from the papers.

## Environment notes

- Project venv: `.venv/` (gitignored), created with `--system-site-packages` so it reuses the existing Homebrew
  torch 2.11. Installed into it: `dmg==1.5.1`, `hydrodl2==1.4.0` (both `--no-deps`), `pykan` (`--no-deps`),
  `pydantic`, `hydra-core`, `omegaconf`, `xarray`, `zarr`, `geopandas`.
- External code: `external/dPLHBVrelease/` (gitignored; clone of commit `6b99377`).
- **Disk space:** the data volume had about 270 MB free after these installs. A fresh torch install failed with
  `ENOSPC`. This needs to be resolved before Phase 1 downloads (Daymet and Annual NLCD alone will be several GB).
  `~/Library/Caches/pip` is 5.1 GB and safe to clear.
