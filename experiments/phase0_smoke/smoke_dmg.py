"""Phase 0 smoke test: dMG (dmg 1.5.1 + hydrodl2 1.4.0) δHBV forward + backward on CPU/MPS with dummy data.

No patches: uses dMG's own CPU-compatible LstmModel, hydrodl2's Hbv (HBV 1.0), and DplModel to wire them.
Runs the static-parameter config (Feng et al. 2022 WRR) and the project's dynamic-parameter config (FC, K0).
"""
import sys
import time
import traceback

import torch
from dmg.models.delta_models.dpl_model import DplModel
from dmg.models.neural_networks.lstm import LstmModel
from hydrodl2.models.hbv.hbv import Hbv

torch.manual_seed(0)
NGAGE, RHO, WARMUP, NFORC, NATTR = 4, 60, 30, 3, 10
NMUL, HIDDEN = 4, 32


def run(name, dynamic_params, device):
    t0 = time.time()
    try:
        config = {"warmup": WARMUP, "nmul": NMUL, "routing": True,
                  "dynamic_params": {"Hbv": dynamic_params}}
        phy = Hbv(config, device=torch.device(device))
        nn = LstmModel(nx=NFORC + NATTR, ny=phy.learnable_param_count, hidden_size=HIDDEN, dr=0.5)
        model = DplModel(phy_model=phy, nn_model=nn, device=device)

        nt = RHO + WARMUP
        x_phy = torch.rand(nt, NGAGE, 3) * torch.tensor([10.0, 20.0, 5.0])  # P (mm/d), T (C), PET (mm/d)
        xc_nn_norm = torch.randn(nt, NGAGE, NFORC + NATTR)  # normalized forcing ++ attributes
        data = {"x_phy": x_phy.to(device), "xc_nn_norm": xc_nn_norm.to(device)}

        out = model(data)
        q = out["streamflow"]
        loss = q.mean()
        loss.backward()
        grads = [p.grad for p in model.parameters() if p.requires_grad]
        ok = all(g is not None and torch.isfinite(g).all() for g in grads)
        print(f"[{name} on {device}] streamflow {tuple(q.shape)}, loss {loss.item():.4f}, "
              f"all grads finite: {ok}, {time.time() - t0:.1f}s")
        return ok
    except Exception:
        print(f"[{name} on {device}] FAILED")
        traceback.print_exc()
        return False


devices = ["cpu"] + (["mps"] if torch.backends.mps.is_available() else [])
results = [run(name, dy, dev)
           for dev in devices
           for name, dy in [("static params", []), ("dynamic FC+K0 (project config)", ["parFC", "parK0"])]]
sys.exit(0 if all(results) else 1)
