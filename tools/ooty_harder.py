"""Is Fireline useful on the Ooty map when fires are harder? Four fixed cases, all reported.

python tools/ooty_harder.py      writes runs/ooty_harder.json

Windy: the same day's wind, scaled so its peak is the strongest daily wind in data/nilgiris/weather_daily.csv
(January to May, 2012 to 2025, the grid point of Ooty). Few crews: the first three of the six.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from fireline import policies
from fireline.experiment import bootstrap
from fireline.planner import Planner
from fireline.snapshot import load
from fireline.world import START, World

SEEDS = range(100, 200)


def peak():
    w = pd.read_csv(ROOT / "data" / "nilgiris" / "weather_daily.csv")
    w = w[(w["latitude"] == 11.5) & (w["longitude"] == 76.75) & (w["date"].str[5:7] <= "05")]
    return float(w["wind_speed_10m_max"].max())


def one(job):
    windy, crews, seed, top = job
    snap = load(ROOT / "data" / "ooty.npz")
    uv = snap.wind_uv * (top / np.hypot(*snap.wind_uv.T).max() if windy else 1)
    snap = replace(snap, wind_uv=uv, units=snap.units[:crews])
    free = World(snap, seed).run(policies.none).ignition
    if not ((free > START) & (free < np.inf)).any():
        return None
    out = [int((free < np.inf).sum())]
    for tactic in (policies.nearest, Planner()):
        w = World(snap, seed).run(tactic)
        out += [int((w.ignition < np.inf).sum()), w.contained_at is not None, w.overrun]
    return out


if __name__ == "__main__":
    top, result = peak(), {"map": "data/ooty.npz", "seeds": "100-199", "windy_peak_m_s": peak(), "cases": []}
    with ProcessPoolExecutor() as pool:
        for windy in (False, True):
            for crews in (6, 3):
                rows = np.array([r for r in pool.map(one, [(windy, crews, s, top) for s in SEEDS]) if r], float)
                gain, worst = rows[:, 1] - rows[:, 4], lambda x: round(float(np.sort(x)[-int(np.ceil(len(x) / 10)):].mean()), 2)
                result["cases"].append({
                    "wind": "windiest day" if windy else "as imported", "crews": crews, "fires": len(rows),
                    "no_action_ha": round(rows[:, 0].mean(), 2), "nearest_ha": round(rows[:, 1].mean(), 2), "fireline_ha": round(rows[:, 4].mean(), 2),
                    "gain_95_range": bootstrap(gain), "wins": int((gain > 0).sum()), "losses": int((gain < 0).sum()),
                    "worst_tenth_nearest_fireline": [worst(rows[:, 1]), worst(rows[:, 4])],
                    "contained_nearest_fireline": [int(rows[:, 2].sum()), int(rows[:, 5].sum())],
                    "crews_caught_nearest_fireline": [int(rows[:, 3].sum()), int(rows[:, 6].sum())]})
                print(result["cases"][-1], flush=True)
    (ROOT / "runs" / "ooty_harder.json").write_text(json.dumps(result, indent=1))
