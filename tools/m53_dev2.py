"""Second development run of the forecast head (seeds 300-323): uncertainty-aware variants of the front-velocity head on the estimated state
(blur of the state before the front is run, and shrinkage), against the model head. Printed + evidence/V53_dev2.json."""
import os
for n in ("OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(n, "1")
import json, warnings
from multiprocessing import Pool
import numpy as np
from scipy.ndimage import gaussian_filter
from tools import arrival51, arrival53, forecast53, sim2
from tools.m53_dev import fmetrics
warnings.filterwarnings("ignore")


def one(seed):
    fire = sim2.make(seed, "X")
    rows = []
    for k in (30, 42, 54):
        _, aff, n30, n60 = sim2.truth(fire, k)
        made = arrival51.run(fire["readings"], k, fire["ignition"], fire["burnable"], fire["fuel"], fire["elevation"], fire["wind_u"], fire["wind_v"], seed=k, particles=48)
        est = arrival53.fuse(made, fire["readings"], k, fire["burnable"])
        b = fire["burnable"]
        sp = forecast53.speed_from_growth(float((made["affected"] >= 0.5).sum()), float((made["arrival"] <= k - 6).sum()))
        heads = {"model_fused": (est["new30"], est["new60"])}
        base = forecast53.head(est["affected"], b, sp, spread=0.6)
        for blur in (3.0, 5.0):
            for scale in (0.4, 0.7):
                heads[f"front_blur{blur}_x{scale}"] = tuple(np.clip(gaussian_filter(x, blur) * scale, 0, 1) * (est["affected"] < 0.5) * b for x in base)
        for w in (0.3, 0.6):
            f = tuple(np.clip(gaussian_filter(x, 4.0) * 0.5, 0, 1) * (est["affected"] < 0.5) * b for x in base)
            heads[f"blend_model{1 - w}_front{w}"] = tuple((1 - w) * m + w * x for m, x in zip((est["new30"], est["new60"]), f))
        rows.append({"seed": seed, "k": k, "fc": {n: {"h30": fmetrics(n30, p[0], b), "h60": fmetrics(n60, p[1], b)} for n, p in heads.items()}})
    return rows


if __name__ == "__main__":
    with Pool(8) as p:
        res = [r for rs in p.map(one, range(300, 324), chunksize=1) for r in rs]
    for name in res[0]["fc"]:
        for h in ("h30", "h60"):
            print("FC", name, h, {m: round(float(np.mean([r["fc"][name][h][m] for r in res if r["fc"][name][h][m] is not None])), 3) for m in ("ap", "skill", "iou20")})
    json.dump(res, open("docs/v5/evidence/V53_dev2.json", "w"), default=float)
