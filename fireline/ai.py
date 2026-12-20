"""Chance that a satellite detects a new fire, per 100 m cell and day, from gradient-boosted trees.

Learned from VIIRS detections around the Nilgiris. A detection is the first time a satellite saw a fire, not the
spot where it started. A cell without one is unlabelled, not safe: clouds and small fires hide. So the output is the
chance of a *detected* fire and sits below the true chance.

python -m fireline.ai      trains on data/nilgiris/ignition.npz, saves the model and its held-out score
"""
import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
from scipy.ndimage import uniform_filter
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import CONFIG
from .snapshot import N

C = CONFIG["ai"]
ROOT = Path(__file__).parent.parent
TABLE = ROOT / "data" / "nilgiris" / "ignition.npz"
MODEL, SCORE = ROOT / "data" / "ignition_model.joblib", ROOT / "runs" / "ignition_model.json"
FUELS = {k: f["name"] for k, f in CONFIG["fuels"].items() if k}
FEATURES = ["temp_c", "humidity", "dry_days", "wind_speed", "moisture", "density", "slope", "road_m", *FUELS.values()]


def _around(layer):
    """Mean over the cells around each cell: one satellite pixel is wider than a cell."""
    return uniform_filter(np.asarray(layer, float), C["around_cells"], mode="nearest")


def ground(elevation, fuel, density, road_m):
    """The features that do not change from day to day. Fuels are shares of the surroundings."""
    dy, dx = np.gradient(elevation, CONFIG["grid"]["cell_m"])
    return {"density": _around(density), "slope": _around(np.degrees(np.arctan(np.hypot(dx, dy)))),
            "road_m": _around(road_m), **{name: _around(fuel == k) for k, name in FUELS.items()}}


def air(temp_c, humidity, grid_height, height):
    """Temperature, humidity (%) and the moisture dead grass and twigs settle at (fraction), at `height` metres.

    Weather is given for one average height. Temperature follows the standard lapse rate, water vapour stays the same.
    Vapour: Magnus formula. Dead fuel: the equilibrium moisture equations of the US fire danger rating system.
    """
    t = temp_c - C["lapse_c_per_km"] / 1000 * (height - grid_height)
    vapour = lambda c: np.exp(17.625 * c / (243.04 + c))
    h = np.clip(humidity * vapour(temp_c) / vapour(t), 1, 100)
    f = 1.8 * t + 32
    moisture = np.select([h < 10, h < 50], [0.03229 + 0.281073 * h - 0.000578 * h * f,
                                            2.22749 + 0.160107 * h - 0.014784 * f],
                         21.0606 + 0.005565 * h ** 2 - 0.00035 * h * f - 0.483199 * h)
    return t, h, moisture / 100


def features(snap, weather, wind_speed):
    t, h, _ = air(weather["temp_c"], weather["humidity"], weather["height_m"], snap.elevation)
    layers = {"temp_c": t, "humidity": h, "dry_days": weather["dry_days"], "wind_speed": wind_speed,
              "moisture": _around(snap.moisture), **ground(snap.elevation, snap.fuel, snap.density, snap.road_m)}
    return np.stack([np.broadcast_to(layers[f], (N, N)).ravel() for f in FEATURES], axis=1).astype(float)


def _logit(p):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return np.log(p / (1 - p)).reshape(-1, 1)


def _chance(model, x):
    score = model["fit"].decision_function(_logit(model["trees"].predict_proba(x)[:, 1]))
    return 1 / (1 + np.exp(model["sampling"] - score))


def train(table_path=TABLE, model_path=MODEL, score_path=SCORE):
    """Fit on the first years, choose size and calibrate on the next, score once on the last."""
    with np.load(table_path, allow_pickle=False) as z:
        assert list(z["features"]) == FEATURES, "the table was made for other features, run tools/get_nilgiris.py table"
        x, found, year, day, cell_days = z["x"].astype(float), z["found"], z["year"], z["day"], dict(zip(z["years"], z["cell_days"]))

    def part(name):
        """Rows of these years. The weight makes the random cell-days stand for all cell-days of their year."""
        k = (year >= C["years"][name][0]) & (year <= C["years"][name][1])
        per_row = {y: cell_days[y] / max((~found & (year == y)).sum(), 1) for y in np.unique(year[k])}
        return x[k], found[k], np.where(found[k], 1.0, [per_row[y] for y in year[k]]), day[k]

    (ax, ay, *_), (cx, cy, cw, _), (tx, ty, tw, tday) = part("train"), part("check"), part("test")
    best = None
    for leaves, rounds in ((4, 60), (4, 150), (8, 60), (8, 150), (16, 150)):
        trees = HistGradientBoostingClassifier(max_leaf_nodes=leaves, max_iter=rounds, learning_rate=0.06, min_samples_leaf=50,
                                               l2_regularization=5.0, early_stopping=False, random_state=0).fit(ax, ay)
        ap = average_precision_score(cy, trees.predict_proba(cx)[:, 1])
        if best is None or ap > best[0]:
            best = ap, trees, {"max_leaf_nodes": leaves, "max_iter": rounds}
    _, trees, size = best
    model = {"trees": trees, "features": FEATURES,
             "fit": LogisticRegression(alpha=1e-6, tol=1e-8).fit(_logit(trees.predict_proba(cx)[:, 1]), cy),
             # Each random row stands for many cell-days. Taken off here, because a fit weighted this far stops at once.
             "sampling": float(np.log(cw[~cy].mean()))}
    simple = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(ax, ay)

    p, q = _chance(model, tx), simple.predict_proba(tx)[:, 1]
    # Uncertainty from redrawing whole weeks, because fires in one dry spell are not independent.
    week, rng, draws = tday // 7, np.random.default_rng(0), []
    rows = [np.flatnonzero(week == w) for w in np.unique(week)]
    for _ in range(C["redraws"]):
        k = np.concatenate([rows[j] for j in rng.integers(0, len(rows), len(rows))])
        if ty[k].any():
            draws.append((average_precision_score(ty[k], p[k]), average_precision_score(ty[k], q[k])))
    draws = np.array(draws)
    between = lambda v: [round(float(b), 4) for b in np.percentile(v, (2.5, 97.5))]
    caught = lambda s, share: float((s[ty] > np.quantile(s[~ty], 1 - share)).mean())

    edges, groups = [0, 0.5, 0.8, 0.9, 0.95, 0.99, 1], []
    cuts = np.quantile(p[~ty], edges)
    cuts[0], cuts[-1] = -np.inf, np.inf
    for lo, hi, a, b in zip(edges, edges[1:], cuts, cuts[1:]):
        k = (p > a) & (p <= b)
        groups.append({"group": f"Lowest {hi:.0%}" if lo == 0 else f"Highest {1 - lo:.0%}" if hi == 1 else f"From {lo:.0%} to {hi:.0%}",
                       "predicted_per_million": round(float(1e6 * np.average(p[k], weights=tw[k])), 2),
                       "detected_per_million": round(float(1e6 * np.average(ty[k], weights=tw[k])), 2), "detections": int(ty[k].sum())})
    score = {"labels": "VIIRS satellite detections, first one of each fire", "region": "around the Nilgiris", "years": C["years"],
             "split": "by whole year", "size": size, "train_detections": int(ay.sum()), "test_detections": int(ty.sum()),
             "cell_days_per_detection": round(float((~ty).sum() / ty.sum()), 1), "guessing": round(float(ty.mean()), 4),
             "average_precision": round(float(average_precision_score(ty, p)), 4), "average_precision_95_range": between(draws[:, 0]),
             "simple_average_precision": round(float(average_precision_score(ty, q)), 4),
             "gain_over_simple_95_range": between(draws[:, 0] - draws[:, 1]),
             "caught_in_riskiest_5_percent": round(caught(p, 0.05), 3), "simple_caught_in_riskiest_5_percent": round(caught(q, 0.05), 3),
             "predicted_per_million": round(float(1e6 * np.average(p, weights=tw)), 2),
             "detected_per_million": round(float(1e6 * np.average(ty, weights=tw)), 2), "calibration": groups}
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)
    score_path.write_text(json.dumps(score, indent=1))
    _load.cache_clear()
    return score


@lru_cache(maxsize=1)
def _load(path):
    if not Path(path).exists():
        raise FileNotFoundError("no ignition model yet, run: python -m fireline.ai")
    return joblib.load(path)


def predict(snap, wind, weather=None):
    """Chance per cell of a detected new fire in a day. Without weather of its own a map gets an assumed dry day."""
    if weather is None:  # a place with a known fire history has a better model
        from . import ai_region
        known = ai_region.predict(snap, float(np.hypot(*wind)))
        if known is not None:
            return np.where(snap.burnable, known, 0.0)
    x = features(snap, weather or snap.weather or C["weather"], float(np.hypot(*wind)))
    return np.where(snap.burnable, _chance(_load(str(MODEL)), x).reshape(N, N), 0.0)


def saved_score():
    return json.loads(SCORE.read_text()) if SCORE.exists() else None


if __name__ == "__main__":
    print(json.dumps(train(), indent=1))
