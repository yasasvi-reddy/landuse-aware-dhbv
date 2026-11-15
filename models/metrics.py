"""Streamflow skill metrics on days with a measured observation (NaN observations are ignored)."""
import numpy as np


def _valid(sim, obs):
    sim, obs = np.asarray(sim, float), np.asarray(obs, float)
    m = np.isfinite(obs) & np.isfinite(sim)
    return sim[m], obs[m]


def nse(sim, obs):
    s, o = _valid(sim, obs)
    return 1 - np.sum((s - o) ** 2) / np.sum((o - o.mean()) ** 2) if len(o) > 1 else np.nan


def kge(sim, obs):
    """Kling-Gupta efficiency (Gupta et al. 2009) and its components r, alpha (sd ratio), beta (mean ratio)."""
    s, o = _valid(sim, obs)
    if len(o) < 2:
        return dict(kge=np.nan, r=np.nan, alpha=np.nan, beta=np.nan)
    r = np.corrcoef(s, o)[0, 1]
    alpha = s.std() / o.std()
    beta = s.mean() / o.mean()
    return dict(kge=1 - np.sqrt((r - 1) ** 2 + (alpha - 1) ** 2 + (beta - 1) ** 2), r=r, alpha=alpha, beta=beta)


def rmse(sim, obs):
    s, o = _valid(sim, obs)
    return float(np.sqrt(np.mean((s - o) ** 2))) if len(o) else np.nan


def all_metrics(sim, obs):
    k = kge(sim, obs)
    _, o = _valid(sim, obs)
    return {"nse": nse(sim, obs), "kge": k["kge"], "kge_r": k["r"], "kge_alpha": k["alpha"], "kge_beta": k["beta"],
            "rmse": rmse(sim, obs), "n_days": int(len(o))}
