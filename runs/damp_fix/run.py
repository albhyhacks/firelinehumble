import json, sys, time
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import numpy as np
ROOT = Path(__file__).parent.parent; sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from fireline import engine as e
from fireline.snapshot import N, STEP, load, wind_by_step
from score_real_fires import judge
SIMS = int(sys.argv[2])
GRID = [(False, 1., 1., 1.)] + list(product((False, True), (.25, .5, .75), (1.,), (.35, .5, .65, .8)))
def one(path):
    s = load(path)
    with np.load(path.with_name(path.stem + "_mapped.npz")) as z: real, end, mt, mm = z["burned"][0], int(z["minute"][0]), z["moisture_time"], z["moisture"]
    burning = np.zeros((N, N), bool); burning[tuple(s.ignition.T)] = True; use = s.burnable & ~burning
    r, c = np.mgrid[:N, :N]; far = np.min([np.hypot(r - a, c - b) for a, b in s.ignition], axis=0)
    w = np.ascontiguousarray(wind_by_step(s, end + 1), dtype=float); cut = np.full((N, N), np.inf); start = cut.copy(); start[tuple(s.ignition.T)] = 0.
    k = np.searchsorted(mt, np.arange(0, end + STEP, STEP), side="right") - 1
    f = mm[k] / mm[mt < end].mean(); out = []
    for hourly, damp, up, speed in GRID:
        scale = f if hourly else np.ones(1)
        m = np.clip(s.moisture[None] * scale[:, None, None], 0.01, 1)
        p = e.PARAMS._replace(odds_damp=damp, odds_up=up, speed_up=speed)
        fires = np.array([e._spread(start, -1., s.elevation, s.fuel, s.density, m, s.burnable, w, cut, q, float(end + 1), scale, p, e.BASE, e.CHANCE, e.LOAD, e.EMBER, e.CELL, STEP, False) for q in range(SIMS)]) <= end
        areas = (fires & use).sum(axis=(1, 2)); j = judge(real, fires.mean(axis=0), areas, far, use)
        j["stalled"] = float((areas < 0.1 * (real & use).sum()).mean()); out.append(j)
    return {"name": path.stem, "moisture": float(s.moisture[real].mean()), "minutes": end, "scores": out}
if __name__ == "__main__":
    t = time.time(); paths = sorted(q for q in (ROOT / "data/real_fires/tune").glob("*.npz") if not q.stem.endswith("_mapped"))
    one(paths[0])  # compile once before the workers start
    print("compiled", round(time.time() - t), flush=True)
    with ProcessPoolExecutor(8) as pool: rows = list(pool.map(one, paths))
    json.dump({"grid": GRID, "sims": SIMS, "rows": rows}, open(sys.argv[1], "w")); print("done", round(time.time() - t))
