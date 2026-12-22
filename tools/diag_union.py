"""Hot-union baseline (docs/v5/DIAG_RESULTS.md): a cell is affected if any arrived reading ever showed it hot (value > 0.5).
Variants: raw, de-speckled, dilated by 2. Fires 100-111 of world X, steps 42 and 66; and the ceiling input (every cell every 2 steps)."""
import warnings
import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter
from tools import sim2
from tools.m51_eval import overlap

warnings.filterwarnings("ignore")
actual, ceiling = [], []
for f in range(100, 112):
    fire = sim2.make(f, "X")
    for k in (42, 66):
        aff = sim2.truth(fire, k)[1]
        r = fire["readings"]
        r = r[(r["available_step"] <= k) & (r["event_step"] >= 0)]
        hot = np.zeros(4096, bool)
        hot[r[r["value"] > 0.5]["cell"].unique()] = True
        h = hot.reshape(64, 64)
        filled = h & (gaussian_filter(h.astype(float), 1.0) > 0.12)
        actual.append((overlap(aff, h)["iou"], overlap(aff, filled)["iou"], overlap(aff, binary_dilation(filled, iterations=2))["iou"]))
        if k == 42:
            h2 = np.zeros(4096, bool)
            for step in range(2, 43, 2):
                h2 |= sim2.intensity(fire, step).ravel() > 0.5
            ceiling.append(overlap(aff, h2.reshape(64, 64))["iou"])
print("actual readings: raw, de-speckled, dilated 2:", np.round(np.mean(actual, 0), 3), " ceiling input:", round(float(np.mean(ceiling)), 3))
