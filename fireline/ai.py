"""Chance that a new fire starts, per cell and day, from gradient-boosted trees.

There are no real labels yet, so it learns from synthetic fires with a pretend satellite: some fires
are missed and some cells are under cloud. A cell without a detection is unlabelled, not safe, so the
output is the chance of a *detected* fire and sits below the true chance.

python -m fireline.ai      trains, saves the model and its held-out score
"""
import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
from scipy.ndimage import gaussian_filter
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import CONFIG
from .snapshot import N
from .synthetic import make_map

C = CONFIG["ai"]
ROOT = Path(__file__).parent.parent
MODEL, SCORE = ROOT / "data" / "ignition_model.joblib", ROOT / "runs" / "ignition_model.json"
FEATURES = ["temp_c", "humidity", "dry_days", "wind_speed", "moisture", "density", "slope", "road_m", "fuel"]


def features(snap, weather, wind_speed, moisture=None):
    dy, dx = np.gradient(snap.elevation, CONFIG["grid"]["cell_m"])
    layers = {**weather, "wind_speed": wind_speed, "moisture": snap.moisture if moisture is None else moisture,
              "density": snap.density, "slope": np.degrees(np.arctan(np.hypot(dx, dy))), "road_m": snap.road_m,
              "fuel": snap.fuel}
    return np.stack([np.broadcast_to(layers[f], (N, N)).ravel() for f in FEATURES], axis=1).astype(float)


def _true_chance(x, year_effect):
    """The hidden rule of the synthetic world. The model never sees it."""
    temp, humid, dry, wind, moist, dens, slope, road, fuel = x.T
    fuel_effect = np.array([0, 0.9, 0.5, 0.3, 0.0, -1.2])[fuel.astype(int)]
    score = (-9.6 + 0.08 * (temp - 28) - 0.035 * (humid - 40) + 0.05 * np.minimum(dry, 20) + 0.06 * wind
             - 14 * (moist - 0.09) + 0.6 * (dens - 0.75) + 0.015 * slope + 2.0 * np.exp(-road / 700) + fuel_effect)
    return 1 / (1 + np.exp(-score - year_effect))


def make_year(year):
    """Synthetic days of one year: features, label (1 detected, 0 unlabelled), weight, and true ignitions."""
    rng = np.random.default_rng([year, 77])
    demo = {s["seed"] for s in CONFIG["demo"]["scenarios"]}
    pool = [s for s in range(100) if s not in demo]  # the demo maps stay unseen
    effect, parts = rng.normal(0, 0.3), []
    maps = [make_map(pool[(year * C["maps_per_year"] + k) % len(pool)]) for k in range(C["maps_per_year"])]
    for day in range(C["days_per_year"]):
        temp, dry = rng.normal(28, 4), rng.integers(0, 30)
        weather = {"temp_c": temp, "humidity": float(np.clip(rng.normal(75 - 1.5 * (temp - 18), 12), 8, 98)), "dry_days": dry}
        for snap in maps:
            x = features(snap, weather, rng.gamma(4, 1.3), np.clip(snap.moisture * (1.35 - 0.02 * dry), 0.02, 0.4))
            fire = rng.random(N * N) < _true_chance(x, effect)
            cloud = gaussian_filter(rng.normal(size=(N, N)), 8, mode="wrap")
            seen = snap.burnable.ravel() & (cloud > np.quantile(cloud, C["cloud_share"])).ravel()
            found = fire & (rng.random(N * N) < C["detect_chance"])
            keep = seen & (found | (rng.random(N * N) < C["keep_unlabelled"]))
            parts.append((x[keep], found[keep], np.where(found, 1, 1 / C["keep_unlabelled"])[keep], fire[keep]))
    return [np.concatenate(p) for p in zip(*parts)]


def _years(span):
    return [np.concatenate(p) for p in zip(*[make_year(y) for y in range(span[0], span[1] + 1)])]


def _logit(p):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return np.log(p / (1 - p)).reshape(-1, 1)


def train(model_path=MODEL, score_path=SCORE):
    """Fit on the first years, choose size and calibrate on the next, score once on the last."""
    (x, y, w, _), (cx, cy, cw, _), (tx, ty, tw, tf) = (_years(C["years"][k]) for k in ("train", "check", "test"))
    best = None
    for leaves, rounds in ((4, 60), (4, 150), (8, 60), (8, 150)):
        trees = HistGradientBoostingClassifier(
            max_leaf_nodes=leaves, max_iter=rounds, learning_rate=0.06, min_samples_leaf=200, l2_regularization=5.0,
            categorical_features=[FEATURES.index("fuel")], early_stopping=False, random_state=0).fit(x, y, w)
        ap = average_precision_score(cy, trees.predict_proba(cx)[:, 1], sample_weight=cw)
        if best is None or ap > best[0]:
            best = ap, trees, {"max_leaf_nodes": leaves, "max_iter": rounds}
    _, trees, size = best
    fit = LogisticRegression(alpha=1e-6).fit(_logit(trees.predict_proba(cx)[:, 1]), cy, cw)
    model = {"trees": trees, "fit": fit, "features": FEATURES}
    simple = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500)).fit(x[:, :-1], y, logisticregression__sample_weight=w)

    p = _chance(model, tx)
    order = np.argsort(p)
    share = np.cumsum(tw[order]) / tw.sum()
    edges = [0, 0.5, 0.8, 0.9, 0.95, 0.99, 1]
    table = []
    for lo, hi in zip(edges, edges[1:]):
        k = order[(share > lo) & (share <= hi)]
        table.append({"group": f"{'Lowest' if lo == 0 else 'Highest' if hi == 1 else 'From'} "
                      + (f"{hi:.0%}" if lo == 0 else f"{1 - lo:.0%}" if hi == 1 else f"{lo:.0%} to {hi:.0%}"),
                      "predicted": float(np.average(p[k], weights=tw[k])), "detected": float(np.average(ty[k], weights=tw[k])),
                      "detections": int(ty[k].sum())})
    top = order[share > 0.95]
    score = {"labels": "synthetic only", "years": C["years"], "split": "by whole year", "size": size,
             "test_detections": int(ty.sum()), "average_precision": float(average_precision_score(ty, p, sample_weight=tw)),
             "logistic_average_precision": float(average_precision_score(ty, simple.predict_proba(tx[:, :-1])[:, 1], sample_weight=tw)),
             "detected_share": float(np.average(ty, weights=tw)), "predicted_share": float(np.average(p, weights=tw)),
             "detections_in_top_5_percent": float(ty[top].sum() / ty.sum()), "calibration": table}
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)
    score_path.write_text(json.dumps(score, indent=1))
    _load.cache_clear()
    return score


def _chance(model, x):
    return model["fit"].predict_proba(_logit(model["trees"].predict_proba(x)[:, 1]))[:, 1]


@lru_cache(maxsize=1)
def _load(path):
    if not Path(path).exists():
        raise FileNotFoundError("no ignition model yet, run: python -m fireline.ai")
    return joblib.load(path)


def predict(snap, wind, weather=None):
    """Chance per cell of a detected new fire in a day. `weather` defaults to the assumed demo day."""
    x = features(snap, weather or C["weather"], float(np.hypot(*wind)))
    return np.where(snap.burnable, _chance(_load(str(MODEL)), x).reshape(N, N), 0.0)


def saved_score():
    return json.loads(SCORE.read_text()) if SCORE.exists() else None


if __name__ == "__main__":
    print(json.dumps(train(), indent=1))
