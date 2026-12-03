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


class LandUseScaledLstm(torch.nn.Module):
    """Model S parameterization network (docs/phase4/preregistration/item9_structured_fc_k0_scaling.md).

    Model A's LSTM sees only the first n_lstm input columns (A's inputs). The last columns are land-use covariates
    (fraction minus catchment reference), which shift the raw (pre-sigmoid) LSTM outputs of FC and K0 by
    beta[p, v] * covariate_v, identically for all nmul components; hydrodl2 then applies its sigmoid and the bounds.
    beta: 2 x n_cov global learnable scalars (rows FC, K0), initialized at 0, so beta = 0 is exactly Model A.
    """

    def __init__(self, lstm, n_lstm, n_cov, fc_channels, k0_channels):
        super().__init__()
        self.lstm = lstm
        self.n_lstm = n_lstm
        self.beta = torch.nn.Parameter(torch.zeros(2, n_cov))
        self.register_buffer("fc_mask", torch.zeros(lstm.linear_out.out_features))
        self.register_buffer("k0_mask", torch.zeros(lstm.linear_out.out_features))
        self.fc_mask[fc_channels] = 1.0
        self.k0_mask[k0_channels] = 1.0

    def forward(self, x):
        out = self.lstm(x[..., :self.n_lstm].contiguous())
        shift = x[..., self.n_lstm:] @ self.beta.T                         # [T, B, 2]: FC shift, K0 shift
        return out + shift[..., :1] * self.fc_mask + shift[..., 1:] * self.k0_mask


def build(n_inputs, cfg=DEFAULTS, device="cpu", n_scaling_covariates=0):
    phy = Hbv({"warmup": cfg["warmup"], "warmup_states": True, "nmul": cfg["nmul"], "routing": True,
               "dynamic_params": {"Hbv": DYNAMIC_PARAMS}}, device=torch.device(device))
    n_lstm = n_inputs - n_scaling_covariates
    nn = LstmModel(nx=n_lstm, ny=phy.learnable_param_count, hidden_size=cfg["hidden_size"], dr=cfg["dropout"])
    if n_scaling_covariates:
        names = list(phy.parameter_bounds)
        ch = {p: list(range(names.index(p) * cfg["nmul"], (names.index(p) + 1) * cfg["nmul"])) for p in DYNAMIC_PARAMS}
        nn = LandUseScaledLstm(nn, n_lstm, n_scaling_covariates, ch["parFC"], ch["parK0"])
    return DplModel(phy_model=phy, nn_model=nn, device=device)


def descaled_parameters(model, xc_nn):
    """Daily physical HBV parameters (dict name -> [T, B, nmul]) for inspecting parameter trajectories."""
    phy = model.phy_model
    with torch.no_grad():
        raw = model.nn_model(xc_nn)
        p, _ = phy._unpack_parameters(raw)
        return {k: v.cpu().numpy() for k, v in phy._descale_phy_parameters(p, dy_list=phy.dynamic_params).items()}
