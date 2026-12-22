"""From the saved per-case scores, no refitting. datasets/raw/.venv/bin/python docs/tracks/evidence/P3/diagnose.py"""
import json
import pickle
from pathlib import Path

import numpy as np

CACHE = Path("datasets/processed/bench")


def step(which, name):
    return pickle.loads(next((CACHE / which).glob("step_" + "?" * 12 + f"_{name}.pkl")).read_bytes())[0]


rows = json.loads((CACHE / "F" / "index.json").read_text())
fires = sorted({r["fire"] for r in rows})


def per_fire(scores, key):
    out = {f: [] for f in fires}
    for j, m in scores.items():
        out[rows[j]["fire"]].append(m[key])
    return np.array([np.mean(out[f]) for f in fires])


print("1. Why the wind ellipse's Brier skill on F is below zero")
zero = per_fire(step("F", "disc"), "brier0")
for name in ("wind_ellipse", "engine_frozen", "disc", "V0"):
    scores = step("F", name)
    lost = per_fire(scores, "brier") - zero            # above 0: worse than predicting no spread, on that fire
    worst = np.argsort(lost)[::-1][:3]
    keep = np.ones(len(fires), bool)
    keep[worst] = False
    print(f"  {name:13} skill {1 - per_fire(scores, 'brier').mean() / zero.mean():+.3f}; without its 3 worst fires "
          f"{1 - per_fire(scores, 'brier')[keep].mean() / zero[keep].mean():+.3f}; fires worse than no spread {(lost > 0).sum()}/{len(fires)}; "
          f"worst {[fires[k] for k in worst]}")

print("2. New growth under 20 ha (known only afterwards): expected area against mapped")
for which in ("G", "F"):
    for name in ("V0", "wind_ellipse"):
        little = [m for m in step(which, name).values() if 0 < m["new"] < 20]
        print(f"  {which} {name:13} cases {len(little)}  median mapped {np.median([m['new'] for m in little]):.0f} ha  "
              f"median expected {np.median([m['area'] for m in little]):.0f} ha  "
              f"median cells called {np.median([m['called'] for m in little]):.0f}")
    large = [m for m in step(which, "V0").values() if m["new"] >= 200]
    print(f"  {which} V0 over 200 ha: median mapped {np.median([m['new'] for m in large]):.0f}  expected {np.median([m['area'] for m in large]):.0f}")
