"""Where the chosen model fails, from out-of-fold forecasts. PYTHONPATH=. python docs/tracks/evidence/A7/diagnose.py"""
import json
from collections import Counter

import numpy as np

from tools import benchmark as B
from tools import progression as P

here = B.OUT
result = json.loads((here / "results_issue.json").read_text())
rows = json.loads((here / "rows_issue.json").read_text())
bench = B.Bench("issue")
meta = {f: P.load(f) for f in bench.fires}
print("chosen by fold:", [(c["trees"]["setting"]["max_leaf_nodes"], c["trees"]["threshold"]) for c in result["chosen_by_fold"]])
print("group sizes:", sorted(Counter(bench.group.values()).values(), reverse=True))
print("by horizon (h): iou / brier skill / area ratio")
for band, m in result["by_horizon_h"].items():
    print(f"  {band:6} " + "   ".join(f"{k} {m[k]['iou']:.3f}/{m[k]['brier_skill']:.3f}/{m[k]['median_area_ratio']:.2f}"
                                     for k in ("wind_ellipse", "trees")), m["trees"]["intervals"])


def fire_means(model, keep):
    out = {}
    for key, m in rows[model].items():
        name, i = key.rsplit("__", 1)
        if keep(name, int(i), m):
            out.setdefault(name, []).append(m["iou"])
    return np.mean([np.mean(v) for v in out.values()]), sum(map(len, out.values()))


wind = {(r["fire"], r["i"]): P.weather(meta[r["fire"]], meta[r["fire"]]["times"][r["i"]]) for r in bench.rows}
new = {k: m["new"] for k, m in rows["trees"].items()}
for label, keep in [("first interval of a fire", lambda n, i, m: i == 0), ("later intervals", lambda n, i, m: i > 0),
                    ("map confidence 1-2", lambda n, i, m: meta[n]["qc"] <= 2), ("map confidence 3", lambda n, i, m: meta[n]["qc"] == 3),
                    ("map confidence 4-5", lambda n, i, m: meta[n]["qc"] >= 4),
                    ("new area under 20 ha", lambda n, i, m: m["new"] < 20), ("20 to 200 ha", lambda n, i, m: 20 <= m["new"] < 200),
                    ("over 200 ha", lambda n, i, m: m["new"] >= 200),
                    ("wind under 3 m/s", lambda n, i, m: np.hypot(wind[n, i]["u"], wind[n, i]["v"]) < 3),
                    ("wind 3 m/s or more", lambda n, i, m: np.hypot(wind[n, i]["u"], wind[n, i]["v"]) >= 3)]:
    a, n = fire_means("trees", keep)
    print(f"  {label:26} trees iou {a:.3f}  wind ellipse {fire_means('wind_ellipse', keep)[0]:.3f}  intervals {n}")

# Calibration of out-of-fold chances: refit per fold and pool the scored cells.
said, happened, weight = [], [], []
for f in range(B.FOLDS):
    model = bench.fit("trees", result["chosen_by_fold"][f]["trees"]["setting"], {n for n in bench.fires if bench.fold[n] != f})
    for j, r in enumerate(bench.rows):
        if bench.fold[r["fire"]] == f:
            x, y, _ = bench.data[j]
            said.append(model(x).astype(np.float32))
            happened.append(y)
            weight.append(np.full(len(y), 1 / len(y) / sum(q["fire"] == r["fire"] for q in bench.rows), np.float32))
p, y, w = (np.concatenate(v) for v in (said, happened, weight))
print("calibration (each fire and interval weighted equally): said -> happened, share of cells")
for low, high in ((0, .01), (.01, .03), (.03, .1), (.1, .2), (.2, .35), (.35, .5), (.5, .7), (.7, 1.01)):
    k = (p >= low) & (p < high)
    if k.any():
        print(f"  {low:.2f}-{min(high, 1):.2f}: said {np.average(p[k], weights=w[k]):.3f}  happened {np.average(y[k], weights=w[k]):.3f}"
              f"  share {w[k].sum() / w.sum():.4f}")
