"""What waiting costs, and how many crews are enough. Asks the normal planner the same question with later or fewer crews."""
from dataclasses import replace

import numpy as np

from .planner import P, Planner, describe
from .snapshot import STEP
from .units import IDLE


def ask(obs, wait=0, crews=None):
    """The planner's forecast if these crews started a fresh plan after `wait` minutes."""
    units = tuple(replace(u, state=IDLE, target=None, worked=0.0, rest_left=max(u.rest_left, float(wait)))
                  for u in obs.units if crews is None or u.id in crews)
    planner = Planner()
    planner.decide(replace(obs, units=units))
    d = planner.decisions[-1]
    return {"headline": describe(d["choice"])[0], "ha": round(d["forecast_ha"], 1), "held_share": d["held_share"]}


def nearest_first(obs):
    """Crew names, the closest to the fire first."""
    fire = np.argwhere(obs.ignition < np.inf)
    return [u.id for u in sorted(obs.units, key=lambda u: np.hypot(*(fire - u.cell).T).min())]


def enough(forecasts):
    """Fewest crews whose forecast is about as good as with all of them. `forecasts` holds ha for 1, 2, ... crews."""
    limit = forecasts[-1] + max(P["enough_ha"], P["enough_share"] * forecasts[-1])
    return next(n for n, ha in enumerate(forecasts, 1) if ha <= limit)


def advise(obs):
    if not obs.units or not np.isfinite(obs.danger).any():
        return None
    names = nearest_first(obs)
    now = ask(obs)
    waits = [{"wait": 0, **now}] + [{"wait": w, **ask(obs, w)} for w in P["advice_waits"]]
    crews = [{"crews": n, **(ask(obs, crews=names[:n]) if n < len(names) else now)} for n in range(1, len(names) + 1)]
    n = enough([c["ha"] for c in crews])
    flip = next((w["wait"] for w in waits if w["headline"] == "FALL BACK"), None) if now["headline"] == "ATTACK" else None
    return {"now": obs.now, "waits": waits, "crews": crews, "enough": n, "send": names[:n], "attack_until": flip}


class Reserve:
    """A policy that sends only as many crews as needed and calls more when a later forecast asks for them."""

    def __init__(self):
        self.planner, self.sent, self.asked, self.crew_minutes = Planner(), [], None, 0

    def __call__(self, obs):
        if not np.isfinite(obs.danger).any():
            return {}
        if len(self.sent) < len(obs.units) and (self.asked is None or obs.now - self.asked >= P["replan_min"]):
            self.asked = obs.now
            names = self.sent + [n for n in nearest_first(obs) if n not in self.sent]
            n = enough([ask(obs, crews=names[:k])["ha"] for k in range(1, len(names) + 1)])
            if n > len(self.sent):
                self.sent, self.planner = names[:n], Planner()
        self.crew_minutes += STEP * len(self.sent)
        return self.planner(replace(obs, units=tuple(u for u in obs.units if u.id in self.sent)))
