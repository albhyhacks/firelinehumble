"""Fire risk for places whose fire history is known: the Nilgiris model.

Same idea as ai.py, with what that model lacks: where fires came in earlier years, recent fires nearby, rain and dry air
over past weeks, terrain, towns, crops and season. ai.predict uses it on the Ooty map and the simpler model elsewhere.

A fire is "fresh" when no satellite saw another one within 2 km in the 30 days before. Only fresh fires are learned, and
only cells and days that could have had one are compared with them.

python -m fireline.ai_region            compares models year by year up to 2023, never opens the test years
python -m fireline.ai_region --final    also trains the chosen one, saves it and scores it on the test years
"""
import json
import sys
from functools import lru_cache

import joblib
import numpy as np
from scipy.optimize import minimize
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score

from . import CONFIG
from .ai import FEATURES as BASIC, ROOT, _logit
from .snapshot import N

C, YEARS = CONFIG["ai"]["region"], CONFIG["ai"]["years"]
TABLE = ROOT / "data" / "nilgiris" / "ignition_region.npz"
INPUTS = ROOT / "data" / "ooty_fire.npz"
MODEL, SCORE = ROOT / "data" / "ignition_region.joblib", ROOT / "runs" / "ignition_region.json"
FEATURES = [*BASIC, "height", "built_2km", "greenness", "crop_1km", "tree_1km", "relief", "slope_north", "slope_east",
            "vpd", "rain_7", "rain_30", "rain_90", "vpd_7", "vpd_30", "vpd_90", "day_of_year", "weekday",
            "past_1km", "past_3km", "past_8km", "recent_region", "recent_5km"]


def past_fires(x, y, year, fires, km):
    """Fires per km2 and year around each place, from EARLIER years only. `fires` has x, y (metres), t (days), year."""
    out = np.zeros(len(x))
    for this in np.unique(year):
        k, i = fires["year"] < this, np.flatnonzero(year == this)
        if k.any():
            d2 = ((x[i, None] - fires["x"][k]) ** 2 + (y[i, None] - fires["y"][k]) ** 2) / 1e6
            out[i] = np.exp(-d2 / 2 / km ** 2).sum(1) / (2 * np.pi * km ** 2) / (this - C["first_year"])
    return out


def recent_fires(x, y, day, fires, km=None):
    """Fires that began 4 to 30 days before, everywhere or within `km`. Nearer days could be the same fire."""
    ago = day[:, None] - np.floor(fires["t"])
    k = (ago >= C["recent_days"][0]) & (ago <= C["recent_days"][1])
    if km:
        k &= (x[:, None] - fires["x"]) ** 2 + (y[:, None] - fires["y"]) ** 2 < (1000 * km) ** 2
    return k.sum(1)


MAKERS = {
    "simple": lambda: HistGradientBoostingClassifier(max_leaf_nodes=4, max_iter=60, learning_rate=0.06, min_samples_leaf=50,
                                                     l2_regularization=5.0, early_stopping=False, random_state=0),
    "boosted": lambda: HistGradientBoostingClassifier(max_leaf_nodes=8, max_iter=200, learning_rate=0.04, min_samples_leaf=50, max_features=0.4,
                                                      l2_regularization=10.0, early_stopping=False, random_state=0),
    "forest": lambda: ExtraTreesClassifier(300, min_samples_leaf=10, max_features=0.4, n_jobs=-1, random_state=0)}


def _calibrate(p, found, stands_for):
    """Line from the model's log-odds to the real log chance. Each random row stands for many cell-days."""
    s, off = _logit(p)[:, 0], np.log(stands_for)

    def loss(v):
        z = v[0] + v[1] * s + off
        return np.mean(np.logaddexp(0, z) - found * z)
    return minimize(loss, [-12.0, 1.0], method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-10}).x


def _chance(model, x):
    a, b = model["line"]
    return 1 / (1 + np.exp(-(a + b * _logit(model["trees"].predict_proba(x)[:, 1])[:, 0])))


def _scores(found, p, day=None):
    out = {"auc": roc_auc_score(found, p), "average_precision": average_precision_score(found, p),
           "caught_in_riskiest_5_percent": (p[found] > np.quantile(p[~found], 0.95)).mean()}
    if day is not None:  # ranks places only: each fire against other places on its own day
        rank = [(p[(day == day[i]) & ~found] < p[i]).mean() for i in np.flatnonzero(found) if ((day == day[i]) & ~found).any()]
        out["same_day_auc"] = np.mean(rank)
    return {k: round(float(v), 4) for k, v in out.items()}


def _range(found, p, q, day):
    """95% range of the gain of p over q, redrawing whole weeks because fires in one dry spell are not independent."""
    week, rng, draws = day // 7, np.random.default_rng(0), []
    rows = [np.flatnonzero(week == w) for w in np.unique(week)]
    for _ in range(CONFIG["ai"]["redraws"]):
        k = np.concatenate([rows[j] for j in rng.integers(0, len(rows), len(rows))])
        if found[k].any():
            a, b = (average_precision_score(found[k], v[k]) for v in (p, q))
            draws.append((a, a - b, roc_auc_score(found[k], p[k]) - roc_auc_score(found[k], q[k])))
    return {n: [round(float(v), 4) for v in np.percentile(d, (2.5, 97.5))]
            for n, d in zip(("average_precision_95_range", "gain_95_range", "auc_gain_95_range"), np.array(draws).T)}


def train(final=False, table_path=TABLE, model_path=MODEL, score_path=SCORE):
    with np.load(table_path, allow_pickle=False) as z:
        assert list(z["features"]) == FEATURES, "the table was made for other features, run tools/get_nilgiris.py history"
        keep = z["year"] <= (YEARS["test"][1] if final else YEARS["check"][1])
        x, found, year, day, stands_for = (z[k][keep] for k in ("x", "found", "year", "day", "stands_for"))
    basic, learn = [FEATURES.index(f) for f in BASIC], year <= YEARS["check"][1]
    tries = {"old model": ("simple", basic), "new, simple": ("simple", slice(None)), "new, boosted": ("boosted", slice(None)),
             "new, forest": ("forest", slice(None))}
    folds, ahead = range(C["first_fold"], YEARS["check"][1] + 1), {n: np.full(len(x), np.nan) for n in tries}
    by_year = {n: {} for n in tries}
    for y in folds:  # learn from the years before, score this one
        a, b = year < y, year == y
        for name, (maker, cols) in tries.items():
            ahead[name][b] = MAKERS[maker]().fit(x[a][:, cols], found[a]).predict_proba(x[b][:, cols])[:, 1]
            by_year[name][y] = _scores(found[b], ahead[name][b], day[b])
    ap = {n: np.array([s["average_precision"] for s in v.values()]) for n, v in by_year.items()}
    wins = lambda a, b: int((ap[a] > ap[b]).sum())
    # Rule set before the run: the boosted trees are small and quick, so the forest must win 6 of 7 years to replace them.
    chosen = "new, forest" if wins("new, forest", "new, boosted") >= C["wins_needed"] else "new, boosted"
    mean = lambda rows: {k: round(float(np.mean([r[k] for r in rows])), 4) for k in rows[0]}
    score = {"labels": "VIIRS satellite detections, fresh fires only", "region": "around the Nilgiris", "split": "each year scored by a model of earlier years",
             "development": {n: {**mean(list(v.values())), "years_better_than_old": wins(n, "old model"), "by_year": v} for n, v in by_year.items()},
             "chosen": chosen, "passes_development": wins(chosen, "old model") >= C["wins_needed"]}
    if not final:
        return score

    maker, cols = tries[chosen]
    b = np.isin(year, folds)
    model = {"trees": MAKERS[maker]().fit(x[learn], found[learn]), "features": FEATURES,
             "line": _calibrate(ahead[chosen][b], found[b], stands_for[b])}
    old = MAKERS["simple"]().fit(x[learn][:, basic], found[learn])
    t = ~learn
    p, q = _chance(model, x[t]), old.predict_proba(x[t][:, basic])[:, 1]
    f, w = found[t], stands_for[t]
    per_million = lambda v, k=slice(None): round(float(1e6 * np.average(v[k], weights=w[k])), 2)
    cuts, edges, groups = np.quantile(p[~f], [0.5, 0.8, 0.95]), ["Lowest 50%", "From 50% to 80%", "From 80% to 95%", "Highest 5%"], []
    for j, name in enumerate(edges):
        k = np.searchsorted(cuts, p) == j
        groups.append({"group": name, "predicted_per_million": per_million(p, k), "detected_per_million": per_million(f, k), "detections": int(f[k].sum())})
    score["test"] = {"years": YEARS["test"], "train_detections": int(found[learn].sum()), "test_detections": int(f.sum()), "guessing": round(float(f.mean()), 4),
                     "new": _scores(f, p, day[t]), "old": _scores(f, q, day[t]), **_range(f, p, q, day[t]),
                     "predicted_per_million": per_million(p), "detected_per_million": per_million(f), "calibration": groups}
    score["test"]["passes"] = score["test"]["gain_95_range"][0] > 0
    joblib.dump(model, model_path, compress=3)
    score_path.write_text(json.dumps(score, indent=1))
    _load.cache_clear()
    return score


@lru_cache(maxsize=1)
def _load():
    if not (MODEL.exists() and INPUTS.exists()):
        return None
    model = joblib.load(MODEL)
    if hasattr(model["trees"], "n_jobs"):
        model["trees"].n_jobs = 1  # threads add the trees in any order, so the last bits would differ between runs
    with np.load(INPUTS, allow_pickle=False) as z:
        return model, dict(z)


def predict(snap, wind_speed):
    """Chance per cell of a fresh detected fire in a day, or None when this is not the map the inputs were made for."""
    ready = _load()
    if ready is None or not np.array_equal(ready[1]["elevation"], snap.elevation):
        return None
    model, have = ready
    x = have["x"].astype(float)
    x[:, FEATURES.index("wind_speed")] = wind_speed
    return _chance(model, x).reshape(N, N)


if __name__ == "__main__":
    print(json.dumps(train("--final" in sys.argv), indent=1))
