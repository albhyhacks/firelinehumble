"""Score the fire engine on many real fires: python tools/score_real_fires.py runs/real_tune.json

Uses the tuning fires of 2015 to 2021. `--final` opens the test fires of 2022 to 2024 instead: once, logged in PROGRESS.md.
The rule is in PLAN.md, 7.6.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from fireline.engine import simulate  # noqa: E402
from fireline.experiment import bootstrap  # noqa: E402
from fireline.snapshot import N, load, wind_by_step  # noqa: E402

FIRES = 200


def judge(real, chance, areas, far, use):
    """Scores of one fire. `far` is each cell's distance to the start in cells, `use` marks the cells that count."""
    y, p, near = real[use], chance[use], -far[use]
    # The guess for overlap: the same number of cells as really burned, closest to the start.
    ring, said = np.zeros(len(y), bool), p >= 0.5
    ring[np.argsort(-near, kind="stable")[:y.sum()]] = True
    overlap = lambda a: float((a & y).sum() / max((a | y).sum(), 1))
    return {"average_precision": float(average_precision_score(y, p)), "average_precision_distance": float(average_precision_score(y, near)),
            "auc": float(roc_auc_score(y, p)), "auc_distance": float(roc_auc_score(y, near)), "overlap": overlap(said), "overlap_circle": overlap(ring),
            "brier": float(((p - y) ** 2).mean()), "brier_no_spread": float(y.mean()),
            "recall": float((said & y).sum() / y.sum()), "area_ratio": float(np.median(areas) / y.sum())}


def one(path):
    snap = load(path)
    with np.load(path.with_name(f"{path.stem}_mapped.npz")) as z:
        real, end = z["burned"][0], int(z["minute"][0])
    burning = np.zeros((N, N), bool)
    burning[tuple(snap.ignition.T)] = True
    use = snap.burnable & ~burning
    fires = np.array([simulate(snap, wind_by_step(snap, end + 1), np.full((N, N), np.inf), s, end + 1) for s in range(FIRES)]) <= end
    r, c = np.mgrid[:N, :N]
    far = np.min([np.hypot(r - a, c - b) for a, b in snap.ignition], axis=0)
    out = judge(real, fires.mean(axis=0), (fires & use).sum(axis=(1, 2)), far, use)
    front = np.median([far[f].max() for f in fires]) / max(far[real & use].max(), 1)
    hour = snap.wind_time < end
    return {"name": path.stem, "minutes": end, "new_ha": int((real & use).sum()), "moisture": round(float(snap.moisture[real].mean()), 3),
            "wind": round(float(np.hypot(*snap.wind_uv[hour].T).mean()), 1), **{k: round(v, 4) for k, v in out.items()}, "front_ratio": round(float(front), 3)}


def main(out, final=False):
    paths = sorted(p for p in (ROOT / "data" / "real_fires" / ("test" if final else "tune")).glob("*.npz") if not p.stem.endswith("_mapped"))
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(one, paths))
    col = {k: np.array([r[k] for r in rows]) for k in rows[0] if k != "name"}
    gain = col["average_precision"] - col["average_precision_distance"]
    result = {"fires": len(rows), "simulations_each": FIRES, "mean": {k: round(float(v.mean()), 3) for k, v in col.items()},
              "median_area_ratio": round(float(np.median(col["area_ratio"])), 3), "median_front_ratio": round(float(np.median(col["front_ratio"])), 3),
              "gain_over_distance": round(float(gain.mean()), 4), "gain_95_range": bootstrap(gain), "better_than_distance": int((gain > 0).sum())}
    result["passes"] = result["gain_95_range"][0] > 0 and 0.5 <= result["median_area_ratio"] <= 2
    Path(out).write_text(json.dumps({**result, "rows": rows}, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], "--final" in sys.argv)
