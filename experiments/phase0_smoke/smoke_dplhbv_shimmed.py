"""Phase 0 diagnostic: run dPLHBVrelease's models on CPU with a runtime shim (repo files untouched).

The shim (1) makes Module.cuda / Tensor.cuda no-ops and (2) replaces CudnnLstm.forward, which calls the
CUDA-only torch._cudnn_rnn kernel, with the portable torch._VF.lstm using the same weights and DropConnect masks.
This only tells us whether the model code is otherwise sound; it is not a clean, supported run.
"""
import sys
import time
import traceback
import types
from pathlib import Path

import torch

_sm = types.ModuleType("statsmodels")
_sm.api = types.ModuleType("statsmodels.api")
sys.modules.setdefault("statsmodels", _sm)
sys.modules.setdefault("statsmodels.api", _sm.api)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "external/dPLHBVrelease/hydroDL-dev"))

torch.nn.Module.cuda = lambda self, *a, **k: self
torch.Tensor.cuda = lambda self, *a, **k: self

from hydroDL.model import rnn  # noqa: E402
from hydroDL.model.dropout import DropMask  # noqa: E402


def _portable_forward(self, input, hx=None, cx=None, doDropMC=False, dropoutFalse=False):
    doDrop = (not dropoutFalse or doDropMC) and self.dr > 0 and (doDropMC or self.training)
    batch = input.size(1)
    hx = input.new_zeros(1, batch, self.hiddenSize) if hx is None else hx
    cx = input.new_zeros(1, batch, self.hiddenSize) if cx is None else cx
    if doDrop:
        self.reset_mask()
        w = [DropMask.apply(self.w_ih, self.maskW_ih, True), DropMask.apply(self.w_hh, self.maskW_hh, True),
             self.b_ih, self.b_hh]
    else:
        w = [self.w_ih, self.w_hh, self.b_ih, self.b_hh]
    output, hy, cy = torch._VF.lstm(input, (hx, cx), w, True, 1, 0.0, self.training, False, False)
    return output, (hy, cy)


rnn.CudnnLstm.forward = _portable_forward

torch.manual_seed(0)
NGAGE, RHO, BUFF, NFORC, NATTR = 4, 60, 30, 3, 10
NMUL, HIDDEN = 4, 32


def dummy(nt):
    x = torch.rand(nt, NGAGE, 3) * torch.tensor([10.0, 20.0, 5.0])  # HBV forcing: P (mm/d), T (C), PET (mm/d)
    z = torch.randn(nt, NGAGE, NFORC + NATTR)  # gA input: normalized forcing ++ attributes repeated over time
    return x, z


def run(name, model):
    t0 = time.time()
    try:
        x, z = dummy(RHO + BUFF)
        out = model(x, z)
        loss = out[:, :, 0].mean()
        loss.backward()
        grads = [p.grad for p in model.parameters() if p.requires_grad]
        ok = all(g is not None and torch.isfinite(g).all() for g in grads)
        print(f"[{name}] out {tuple(out.shape)}, loss {loss.item():.4f}, all grads finite: {ok}, "
              f"{time.time() - t0:.1f}s")
    except Exception:
        print(f"[{name}] FAILED")
        traceback.print_exc()


run("MultiInv_HBVModel (static params, Feng 2022 WRR)",
    rnn.MultiInv_HBVModel(ninv=NFORC + NATTR, nfea=12, nmul=NMUL, hiddeninv=HIDDEN, inittime=BUFF, routOpt=True))
run("MultiInv_HBVTDModel (dynamic BETA + ET shape)",
    rnn.MultiInv_HBVTDModel(ninv=NFORC + NATTR, nfea=13, nmul=NMUL, hiddeninv=HIDDEN, inittime=BUFF, routOpt=True,
                            tdlst=[1, 13], ETMod=True))
for name in ("HBV1_0", "HBV1_1p"):
    nfea = 13 if name == "HBV1_0" else 14
    run(f"dHBVModel {name}",
        rnn.dHBVModel(ninv=NFORC + NATTR, nfea=nfea, nmul=NMUL, hiddeninv=HIDDEN, inittime=BUFF, routOpt=True,
                      tdlst=[1, 13], ETMod=True, model_name=name))
