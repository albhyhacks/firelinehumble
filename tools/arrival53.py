"""v5.3, experimental (docs/v5/PROTOCOL_V53.md): v5.2's evidence-first idea with a single estimator run, a bounded adaptive second run,
barrier-respecting expansion, and a front-velocity forecast head when the development runs favour it. v5.1 and v5.2 are used unchanged."""
import time

import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter, uniform_filter

from tools import arrival51, arrival52, forecast53

N = 64
PARTICLES = 48
SECOND_RUN_BELOW_S = 6.0       # a second run only when the first one took less than this: bounded total time
MIN_HOT, GATE, STRONG, PE = 2, 0.05, 4, 0.9
EXPAND, PE_EXPAND = "cross", 0.6        # one step over burnable ground in the four directions (no diagonal squeezing past a barrier corner)
FORECAST = "model"             # "model" (v5.1 ensemble) or "front" (front velocity), set from the development runs
CROSS = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)


def fuse(made, readings, k, burnable, expand=EXPAND, pe=PE, pe_expand=PE_EXPAND, min_hot=MIN_HOT, gate=GATE, strong=STRONG):
    burnable = np.asarray(burnable, bool).reshape(N, N)
    hot = arrival52.hot_cells(readings, k, made["flipped"])
    count = uniform_filter(hot.astype(float), 7, mode="constant") * 49
    near = gaussian_filter(made["affected"], 3.0) > gate
    core = (hot & (count >= min_hot - 1e-9) & near | hot & (count >= strong - 1e-9)) & burnable          # independent spot detection: strong clusters anywhere
    if expand == "cross":
        grown = binary_dilation(core, CROSS) & burnable & ~core
    elif expand == "box":
        grown = binary_dilation(core, np.ones((3, 3))) & burnable & ~core
    else:
        grown = np.zeros_like(core)
    p = np.maximum(np.maximum(made["affected"], pe * core), pe_expand * grown)
    out = dict(made)
    out["affected"], out["core"], out["grown"] = p, core, grown
    keep = (1 - p) / np.maximum(1 - made["affected"], 1e-3)
    for key in ("new30", "new60"):
        out[key] = np.clip(made[key] * keep, 0, 1)
    return out


def run(readings, k, ignition, burnable, fuel, elevation, wind_u, wind_v, seed=0, **kw):
    t0 = time.time()
    best = arrival51.run(readings, k, ignition, burnable, fuel, elevation, wind_u, wind_v, seed=seed, particles=PARTICLES)
    first_s = time.time() - t0
    if first_s < SECOND_RUN_BELOW_S:
        second = arrival51.run(readings, k, ignition, burnable, fuel, elevation, wind_u, wind_v, seed=seed + 1000, particles=PARTICLES)
        if second["ll_mean"] > best["ll_mean"]:
            best = second
    out = fuse(best, readings, k, burnable, **kw)
    if FORECAST == "front":
        area_now = float((best["affected"] >= 0.5).sum())
        before = float(np.isfinite(best["arrival"]).sum() and (best["arrival"] <= k - 6).sum())
        speed = forecast53.speed_from_growth(area_now, before)
        out["new30"], out["new60"] = forecast53.head(out["affected"], burnable, speed)
    return out
