"""What waiting costs: the normal planner, asked again with crews that start later.

Two other ideas failed their rules and were dropped (runs/dev_advice.json, runs/dev_reserve.json): a deadline for
attacking, and sending fewer crews. Their code is in commit 6dbbc51.
"""
from dataclasses import replace

import numpy as np

from .planner import P, Planner
from .units import IDLE


def ask(obs, wait):
    """Forecast hectares burned if all crews started a fresh plan after `wait` minutes."""
    units = tuple(replace(u, state=IDLE, target=None, worked=0.0, rest_left=max(u.rest_left, float(wait))) for u in obs.units)
    planner = Planner()
    planner.decide(replace(obs, units=units))
    return planner.decisions[-1]["forecast_ha"]


def waiting(obs):
    """Extra hectares burned for each wait, or nothing when there is no fire to fight."""
    if not obs.units or not np.isfinite(obs.danger).any():
        return []
    now = ask(obs, 0)
    return [{"wait": w, "extra_ha": round(ask(obs, w) - now, 1)} for w in P["advice_waits"]]
