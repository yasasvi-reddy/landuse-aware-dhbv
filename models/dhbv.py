"""δHBV as used for Models A, B and C: dMG LSTM parameterization network (gA) + hydrodl2 HBV 1.0.

Dynamic HBV parameters are fixed to FC and K0 for every model (decision 2026-11-13, docs/phase0). All other HBV
parameters and the routing parameters are static, taken from the LSTM's last time step of each window. The only
thing that differs between Models A, B and C is the width of the LSTM input (which blocks it receives).
"""
import torch
from dmg.models.delta_models.dpl_model import DplModel
from dmg.models.neural_networks.lstm import LstmModel
from hydrodl2.models.hbv.hbv import Hbv

DYNAMIC_PARAMS = ["parFC", "parK0"]

# Published dPLHBV settings (Feng et al. 2022 WRR; dPLHBVrelease traindPLHBV.py), used unchanged.
DEFAULTS = {
    "hidden_size": 256,
    "dropout": 0.5,
    "nmul": 16,
    "warmup": 365,
    "rho": 365,
    "batch_size": 100,
    "epochs": 50,
    "loss_alpha": 0.25,
    "optimizer": "Adadelta",
    "seed": 111111,
}


def build(n_inputs, cfg=DEFAULTS, device="cpu"):
    phy = Hbv({"warmup": cfg["warmup"], "warmup_states": True, "nmul": cfg["nmul"], "routing": True,
               "dynamic_params": {"Hbv": DYNAMIC_PARAMS}}, device=torch.device(device))
    nn = LstmModel(nx=n_inputs, ny=phy.learnable_param_count, hidden_size=cfg["hidden_size"], dr=cfg["dropout"])
    return DplModel(phy_model=phy, nn_model=nn, device=device)


def descaled_parameters(model, xc_nn):
    """Daily physical HBV parameters (dict name -> [T, B, nmul]) for inspecting parameter trajectories."""
    phy = model.phy_model
    with torch.no_grad():
        raw = model.nn_model(xc_nn)
        p, _ = phy._unpack_parameters(raw)
        return {k: v.cpu().numpy() for k, v in phy._descale_phy_parameters(p, dy_list=phy.dynamic_params).items()}
