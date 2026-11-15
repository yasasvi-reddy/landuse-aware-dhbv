"""Hamon potential evapotranspiration (Lu et al. 2005), docs/phase2/design.md section 4."""
import numpy as np

from definitions import HAMON_KPEC


def hamon_pet(tmean_c, dayl_s, kpec=HAMON_KPEC):
    """Daily PET (mm/day) from mean air temperature (deg C) and day length (seconds)."""
    t = np.asarray(tmean_c, dtype=float)
    ld = np.asarray(dayl_s, dtype=float) / 3600.0 / 12.0
    esat = 6.108 * np.exp(17.26939 * t / (t + 237.3))
    rhosat = 216.7 * esat / (t + 273.3)
    return 0.1651 * ld * rhosat * kpec
