"""Controlled coverage / noise / sampling-interval experiments (docs/v5/V53_RESULTS.md), v5.3 state estimate. Dev seeds 100-105, steps 42 and 66.
Each factor varied alone from the base (25% of cells, noise 0.04, every 6 steps, no delay). Not a ceiling: the numbers depend on the estimator."""
import os
for n in ("OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(n, "1")
import json, warnings
from multiprocessing import Pool
import numpy as np
import pandas as pd
from tools import arrival51, arrival53, sim2
from tools.m51_eval import overlap
warnings.filterwarnings("ignore")
BASE = dict(cover=0.25, noise=0.04, every=6)
GRID = [("base", {})] + [(f"cover_{c}", {"cover": c}) for c in (0.05, 0.1, 0.5)] + [(f"noise_{n}", {"noise": n}) for n in (0.0, 0.1, 0.2)] + [(f"every_{e}", {"every": e}) for e in (3, 12)]


def readings(fire, k, cover, noise, every, rng):
    rows = []
    for step in range(every, k + 1, every):
        truth = sim2.intensity(fire, step)
        cells = np.flatnonzero(rng.random(sim2.N ** 2) < cover)
        v = truth.ravel()[cells] + rng.normal(0, noise, len(cells))
        rows.append(pd.DataFrame({"scenario_id": "S", "source_id": "IDEAL", "cell": cells, "event_step": step, "available_step": step, "value": np.clip(v, 0, 1), "quality": 1.0}))
    return pd.concat(rows, ignore_index=True)


def one(task):
    seed, k = task
    fire = sim2.make(seed, "X")
    aff = sim2.truth(fire, k)[1]
    out = {"seed": seed, "k": k}
    for name, kw in GRID:
        cfg = {**BASE, **kw}
        rd = readings(fire, k, rng=np.random.default_rng(seed * 100 + k), **cfg)
        made = arrival51.run(rd, k, fire["ignition"], fire["burnable"], fire["fuel"], fire["elevation"], fire["wind_u"], fire["wind_v"], seed=k, particles=48)
        f = arrival53.fuse(made, rd, k, fire["burnable"])
        out[name] = {"v51": overlap(aff, made["affected"]), "v53_state": overlap(aff, f["affected"])}
    return out


if __name__ == "__main__":
    with Pool(8) as p:
        res = p.map(one, [(s, k) for s in range(100, 106) for k in (42, 66)], chunksize=1)
    summ = {n: {m: {x: round(float(np.mean([r[n][m][x] for r in res])), 3) for x in ("iou", "precision", "recall")} for m in ("v51", "v53_state")} for n, _ in GRID}
    for n, v in summ.items():
        print(n, v)
    json.dump(summ, open("docs/v5/evidence/V53_coverage_noise.json", "w"), indent=1)
