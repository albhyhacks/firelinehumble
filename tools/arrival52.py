"""v5.2, experimental (docs/v5/PROTOCOL_V52.md): v5.1 plus (1) evidence first: cells near a hot reading are affected whatever the front model
says, (2) the best-fitting of several runs. v5.1 (tools/arrival51.py) is used unchanged; this module only adds a layer on top."""
import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter, uniform_filter

from tools import arrival51

N = 64
RADIUS = 1          # cells of dilation around a hot reading
MIN_HOT = 2         # hot cells needed in a 7x7 window to count as evidence
PE = 0.9            # probability given to a cell the evidence covers (set on development seeds, see protocol)
GATE = 0.05        # 0: no gate
STRONG = 4         # hot cells in a 7x7 window that make a cluster count anywhere
RUNS = 2            # runs of v5.1 with different seeds; the best fit by the model's own log-likelihood is kept


def hot_cells(readings, k, flipped):
    """Cells with at least one arrived hot reading (value > 0.5; < 0.5 for a source the estimator reads upside down)."""
    d = readings[(readings["available_step"] <= k) & (readings["event_step"] >= 0)]
    v = d["value"].to_numpy()
    flip = d["source_id"].map(lambda s: flipped.get(str(s), 0.0) > 0.5).to_numpy()
    hot = np.where(flip, (1 - v) > 0.5, v > 0.5)
    mask = np.zeros(N * N, bool)
    mask[d["cell"].to_numpy()[hot]] = True
    return mask.reshape(N, N)


def evidence(hot, burnable, radius=RADIUS, min_hot=MIN_HOT):
    keep = hot & (uniform_filter(hot.astype(float), 7, mode="constant") * 49 >= min_hot - 1e-9)
    return binary_dilation(keep, np.ones((3, 3)), iterations=radius) & burnable


def fuse(made, readings, k, burnable, radius=RADIUS, min_hot=MIN_HOT, pe=PE, gate=GATE, strong=STRONG):
    """gate: a lightly supported hot cluster (fewer than `strong` hot cells in a 7x7 window) counts only near the model's own fire."""
    burnable = np.asarray(burnable, bool).reshape(N, N)
    hot = hot_cells(readings, k, made["flipped"])
    ev = evidence(hot, burnable, radius, min_hot)
    if gate > 0:
        near = gaussian_filter(made["affected"], 3.0) > gate
        solid = evidence(hot & (uniform_filter(hot.astype(float), 7, mode="constant") * 49 >= strong - 1e-9), burnable, radius, 1)
        ev = (ev & near) | solid
    p = np.maximum(made["affected"], pe * ev)
    out = dict(made)
    out["affected"] = p
    out["evidence"] = ev
    keep = (1 - p) / np.maximum(1 - made["affected"], 1e-3)
    for key in ("new30", "new60"):
        out[key] = np.clip(made[key] * keep, 0, 1)
    out["burning"] = np.maximum(made["burning"], 0)             # burning state is left to the model: a hot reading is not a current fire
    return out


def run(readings, k, ignition, burnable, fuel, elevation, wind_u, wind_v, seed=0, runs=RUNS, **kw):
    best = None
    for i in range(runs):
        made = arrival51.run(readings, k, ignition, burnable, fuel, elevation, wind_u, wind_v, seed=seed + 1000 * i, **kw)
        if best is None or made["ll_mean"] > best["ll_mean"]:
            best = made
    return fuse(best, readings, k, burnable)
