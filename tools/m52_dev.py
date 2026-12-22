"""Development runs for v5.2 on seeds 200-223 of world X (printed only; setting of RADIUS, MIN_HOT, PE and RUNS)."""
import os
for n in ("OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(n, "1")
import json, warnings, sys
from multiprocessing import Pool
import numpy as np
from tools import arrival51, arrival52, sim2
from tools.m51_eval import overlap
warnings.filterwarnings("ignore")
CUTS = (18, 30, 42, 54, 66)
VARIANTS = {"r1_m2": (1, 2, 0.0, 4), "r1_m3": (1, 3, 0.0, 4), "r0_m2": (0, 2, 0.0, 4), "r1_m2_g05": (1, 2, 0.05, 4), "r1_m2_g05_s6": (1, 2, 0.05, 6), "r2_m2_g10": (2, 2, 0.10, 4), "r1_m1_g05": (1, 1, 0.05, 4)}


def one(seed):
    fire = sim2.make(seed, "X")
    rows = []
    for k in CUTS:
        aff = sim2.truth(fire, k)[1]
        runs = [arrival51.run(fire["readings"], k, fire["ignition"], fire["burnable"], fire["fuel"], fire["elevation"], fire["wind_u"], fire["wind_v"], seed=k + 1000 * i) for i in range(2)]
        best = max(runs, key=lambda m: m["ll_mean"])
        notyet = ~aff & fire["burnable"]
        row = {"seed": seed, "k": k, "single": overlap(aff, runs[0]["affected"]), "best2": overlap(aff, best["affected"])}
        for name, (r, m, gt, st) in VARIANTS.items():
            for tag, made in (("single", runs[0]), ("best2", best)):
                f = arrival52.fuse(made, fire["readings"], k, fire["burnable"], r, m, gate=gt, strong=st)
                row[f"{tag}_{name}"] = {**overlap(aff, f["affected"]), "fp": float((f["affected"][notyet] >= 0.5).mean()), "ev_precision": float(aff[f["evidence"]].mean()) if f["evidence"].any() else None}
        rows.append(row)
    return rows


if __name__ == "__main__":
    with Pool(8) as p:
        res = [r for rs in p.map(one, range(200, 224), chunksize=1) for r in rs]
    keys = [k for k in res[0] if k not in ("seed", "k")]
    for k in keys:
        print(k, {m: round(float(np.mean([r[k][m] for r in res])), 3) for m in ("iou", "precision", "recall", "area_error")}, "fp", round(float(np.mean([r[k].get("fp", np.nan) for r in res])), 3) if "fp" in res[0][k] else "", "ev_prec", round(float(np.nanmean([r[k].get("ev_precision") or np.nan for r in res])), 3) if "ev_precision" in res[0][k] else "")
    json.dump(res, open("docs/v5/evidence/V52_dev2.json", "w"), default=float)
