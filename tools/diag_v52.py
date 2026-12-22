"""Isolation of the remaining limit with v5.2 (docs/v5/V52_RESULTS.md): the same four inputs as diag.py 'information' (actual readings;
actual coverage with noise-free true values; dense noisy; dense noise-free), plus a physics-only check. Dev seeds 100-111, steps 42, 66."""
import os
for n in ("OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(n, "1")
import json, warnings
from multiprocessing import Pool
import numpy as np
from tools import arrival51, arrival52, diag, sim2
from tools.m51_eval import overlap
warnings.filterwarnings("ignore")


def one(task):
    seed, k = task
    fire = sim2.make(seed, "X")
    rng = np.random.default_rng(seed)
    r = fire["readings"]
    r = r[(r["available_step"] <= k) & (r["event_step"] >= 0)]
    t = r["event_step"].to_numpy()
    vals = np.empty(len(r))
    for step in np.unique(t):
        m = t == step
        vals[m] = sim2.intensity(fire, int(step)).ravel()[r["cell"].to_numpy()[m]]
    aff = sim2.truth(fire, k)[1]
    out = {"seed": seed, "k": k}
    for name, rd in {"actual": r, "clean_values_same_coverage": r.assign(value=vals), "dense_noisy": diag.dense(fire, k, 0.08, rng), "dense_clean": diag.dense(fire, k, 0.0, rng)}.items():
        made = arrival51.run(rd, k, fire["ignition"], fire["burnable"], fire["fuel"], fire["elevation"], fire["wind_u"], fire["wind_v"], seed=k)
        f = arrival52.fuse(made, rd, k, fire["burnable"])
        out[name] = {"v51": overlap(aff, made["affected"]), "v52": overlap(aff, f["affected"])}
    return out


if __name__ == "__main__":
    with Pool(8) as p:
        res = p.map(one, [(s, k) for s in range(100, 112) for k in (42, 66)], chunksize=1)
    summ = {n: {m: {x: round(float(np.mean([r[n][m][x] for r in res])), 3) for x in ("iou", "precision", "recall")} for m in ("v51", "v52")} for n in res[0] if n not in ("seed", "k")}
    print(json.dumps(summ, indent=1))
    json.dump(summ, open("docs/v5/evidence/V52/isolation.json", "w"), indent=1)
