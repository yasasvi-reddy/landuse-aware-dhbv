"""Phase 0 smoke test: run dPLHBVrelease's MultiInv_HBVModel unmodified on CPU with dummy data.

Expects the repo cloned at external/dPLHBVrelease. No patches applied.
"""
import sys
import traceback
from pathlib import Path

import types

import torch

# hydroDL/__init__ imports post/plot.py, which needs statsmodels; plotting is irrelevant here, so stub it.
_sm = types.ModuleType("statsmodels")
_sm.api = types.ModuleType("statsmodels.api")
sys.modules.setdefault("statsmodels", _sm)
sys.modules.setdefault("statsmodels.api", _sm.api)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "external/dPLHBVrelease/hydroDL-dev"))

torch.manual_seed(0)
NGAGE, RHO, BUFF, NFORC, NATTR = 4, 60, 30, 3, 10
NFEA, NMUL, HIDDEN = 12, 4, 32

try:
    from hydroDL.model import rnn
    print("import ok")
    model = rnn.MultiInv_HBVModel(ninv=NFORC + NATTR, nfea=NFEA, nmul=NMUL, hiddeninv=HIDDEN,
                                  inittime=BUFF, routOpt=True)
    print("construct ok")
    x = torch.rand(RHO + BUFF, NGAGE, 3) * torch.tensor([10.0, 20.0, 5.0])  # P, T, PET
    z = torch.randn(RHO + BUFF, NGAGE, NFORC + NATTR)
    out = model(x, z)
    print("forward ok", tuple(out.shape))
    out[:, :, 0].mean().backward()
    print("backward ok")
except Exception:
    traceback.print_exc()
    sys.exit(1)
