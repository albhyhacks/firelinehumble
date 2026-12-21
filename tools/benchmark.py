"""Score every model of docs/tracks/PROTOCOL.md on the development fires, nested over spatial-temporal folds.

    PYTHONPATH=. python tools/benchmark.py cache     features, truth and engine forecasts of every interval, once per mode
    PYTHONPATH=. python tools/benchmark.py run       fit, pick and score; writes docs/tracks/evidence/A7/results.json
Add `perfect` to either for the secondary weather mode.
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from hashlib import sha256
from itertools import product

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from fireline.engine import BASE, CELL, CHANCE, PARAMS, _spread
from fireline.snapshot import STEP
from tools import progression as P
from tools.evaluate import gain_range

CACHE = P.ROOT / "datasets" / "processed" / "bench"
OUT = P.ROOT / "docs" / "tracks" / "evidence" / "A7"
FOLDS, SEEDS, POSITIVES, NEGATIVES = 5, 30, 300, 900
THRESHOLDS = np.array([.01, .02, .05, .1, .15, .2, .25, .3, .35, .4, .45, .5, .6, .7])
ENGINE = list(product((0.35, 1.0, 2.0), (1.0, 1.5, 2.0, 2.7)))     # speed scale, chance scale
TREES = [dict(max_leaf_nodes=15, max_iter=200), dict(max_leaf_nodes=31, max_iter=200)]
COLUMN = {n: k for k, n in enumerate(P.FEATURES)}
LINEAR = {"disc": ["log_d", "log_h"], "wind_ellipse": ["log_d", "log_h", "wind_along", "wind"], "persistence": ["log_need"]}


def intervals_of(name):
    fire = P.load(name)
    for i, h in P.intervals(fire):
        yield fire, i, h


def engine_chance(fire, known, h, wx, cells, far, setting):
    """Share of engine fires that burn each scored cell within h hours, from the burned area at issue time."""
    speed, chance_scale = setting
    keep = np.argwhere(cells | known["burned"])
    top, left = keep.min(axis=0)
    bottom, right = keep.max(axis=0) + 1
    side = max(bottom - top, right - left)      # the engine wants a square
    cut_out = (slice(top, top + side), slice(left, left + side))

    def square(a, fill):
        part = a[cut_out]
        out = np.full((side, side), fill, part.dtype)
        out[: part.shape[0], : part.shape[1]] = part
        return out

    fuel = square(fire["fuel"], 0)
    lit = np.where(square(known["burned"], False), 0.0, np.inf)
    moisture = P.air(wx["temp"], wx["humidity"], fire["weather_height_m"], float(fire["elevation"][known["burned"]].mean()))[2]
    density, wet = square(fire["density"], 0.0), np.full((side, side), max(float(moisture), 0.01))
    elevation = square(fire["elevation"].astype(float), 0.0)
    wind, cut, end = np.array([[wx["u"], wx["v"]]]), np.full((side, side), np.inf), h * 60.0
    total = np.zeros((side, side))
    for seed in range(SEEDS):
        total += _spread(lit, -1.0, elevation, fuel, density, wet, fuel > 0, wind, cut, seed, end, PARAMS,
                         BASE * speed, np.minimum(CHANCE * chance_scale, 0.99), CELL, STEP, False) <= end
    full = np.zeros(cells.shape)
    part = full[cut_out]
    part[:] = total[: part.shape[0], : part.shape[1]] / SEEDS
    return full[cells]


def measure(p, y, missed):
    """Scores of one interval from the chances of its scored cells."""
    said = p[None, :] >= THRESHOLDS[:, None]
    both, n = (said & y).sum(axis=1), int(y.sum())
    union = said.sum(axis=1) + n + missed - both
    return {"iou": np.where(union, both / np.maximum(union, 1), 0.0), "brier": float(np.mean((p - y) ** 2)),
            "brier0": float(y.mean()), "ap": float(average_precision_score(y, p)) if n else np.nan,
            "area": float(p.sum()), "new": n + missed}


def cache_one(args):
    name, mode = args
    rows = []
    for fire, i, h in intervals_of(name):
        known = P.state(fire, i)
        if not known["burned"].any():
            continue
        wx = P.weather(fire, known["t"], fire["times"][i + 1] if mode == "perfect" else None)
        scored, far, near = P.zone(fire, known, h)
        cells, y, missed = P.truth(fire, i, scored, known["burned"])
        if not y.sum() + missed or not len(y):
            continue
        x = P.features(fire, i, h, cells, far, near, known, wx)
        np.savez(CACHE / mode / f"{name}__{i}.npz", x=x.astype(np.float16), y=y, missed=missed)
        engine = [measure(engine_chance(fire, known, h, wx, cells, far, s), y, missed) for s in ENGINE]
        rows.append({"fire": name, "i": i, "h": h, "cells": len(y), "engine": engine})
    return rows


def cache(mode):
    (CACHE / mode).mkdir(parents=True, exist_ok=True)
    began = time.time()
    with ProcessPoolExecutor() as pool:
        rows = [r for part in pool.map(cache_one, [(n, mode) for n in P.names()]) for r in part]
    for r in rows:
        r["engine"] = [{k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in m.items()} for m in r["engine"]]
    (CACHE / mode / "index.json").write_text(json.dumps(rows))
    print(len(rows), "intervals,", sum(r["cells"] for r in rows), "cells,", round(time.time() - began), "s")


def groups(names):
    """Fires that started within a day of each other, or whose maps come within 10 km, share a group."""
    info = {n: P.load(n) for n in names}
    day = {n: datetime.fromisoformat(f["t0"]).date().toordinal() for n, f in info.items()}
    box = {}
    for n, f in info.items():       # the fire's own extent: the maps add 10 km of margin around it
        rows, cols = np.nonzero(np.isfinite(f["arrival"]))
        box[n] = (f["x0"] + 100 * cols.min(), f["x0"] + 100 * cols.max(), f["y1"] - 100 * rows.max(), f["y1"] - 100 * rows.min())

    def near(a, b):
        p, q = box[a], box[b]
        dx, dy = max(p[0] - q[1], q[0] - p[1], 0), max(p[2] - q[3], q[2] - p[3], 0)
        return np.hypot(dx, dy) <= 10_000

    group = {}
    for n in sorted(names):
        if n in group:
            continue
        stack, group[n] = [n], n
        while stack:
            a = stack.pop()
            for b in sorted(names):
                if b not in group and (abs(day[a] - day[b]) <= 1 or near(a, b)):
                    group[b] = n
                    stack.append(b)
    return group, {n: datetime.fromisoformat(f["t0"]).year for n, f in info.items()}


def deal(group, size_of):
    """Whole groups to FOLDS folds, largest first, ties in an order fixed by a hash."""
    members = {}
    for n, g in group.items():
        members.setdefault(g, []).append(n)
    size, out = [0] * FOLDS, {}
    for g in sorted(members, key=lambda g: (-sum(size_of[n] for n in members[g]), sha256(g.encode()).hexdigest())):
        f = size.index(min(size))
        size[f] += sum(size_of[n] for n in members[g])
        out.update({n: f for n in members[g]})
    return out


class Bench:
    def __init__(self, mode):
        self.dir = CACHE / mode
        self.rows = json.loads((self.dir / "index.json").read_text())
        self.data = []
        for r in self.rows:
            with np.load(self.dir / f"{r['fire']}__{r['i']}.npz") as z:
                self.data.append((z["x"], z["y"], int(z["missed"])))
        self.fires = sorted({r["fire"] for r in self.rows})
        self.group, self.year = groups(self.fires)
        count = {f: sum(r["fire"] == f for r in self.rows) for f in self.fires}
        self.fold = deal(self.group, count)
        self.sample()

    def sample(self):
        """Training rows. Weights keep each interval's share of burned cells, and every fire counts the same."""
        rng = np.random.default_rng(0)
        self.train_rows = []
        for r, (x, y, _) in zip(self.rows, self.data):
            share = 1 / sum(q["fire"] == r["fire"] for q in self.rows)
            take, weight = [], []
            for flag, most in ((True, POSITIVES), (False, NEGATIVES)):
                k = np.flatnonzero(y == flag)
                if len(k):
                    pick = rng.choice(k, min(most, len(k)), replace=False)
                    take.append(pick)
                    weight.append(np.full(len(pick), share * len(k) / len(y) / len(pick)))
            take = np.concatenate(take)
            self.train_rows.append((x[take], y[take], np.concatenate(weight)))

    def fit(self, kind, setting, fires):
        parts = [self.train_rows[j] for j, r in enumerate(self.rows) if r["fire"] in fires]
        x, y, w = (np.concatenate([p[k] for p in parts]) for k in range(3))
        x, w = x.astype(np.float32), w * len(w) / w.sum()
        if kind == "trees":
            setting = dict(setting)
            used = setting.pop("columns", P.BASIC)
            model = HistGradientBoostingClassifier(**setting, learning_rate=0.05, min_samples_leaf=200, l2_regularization=5.0,
                                                   early_stopping=False, random_state=0, categorical_features=[COLUMN["fuel"]])
            model.fit(x[:, :used], y, sample_weight=w)
            return lambda x: model.predict_proba(x[:, :used].astype(np.float32))[:, 1]
        model = make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(max_iter=2000, C=10.0))
        model.fit(columns(x, kind), y, logisticregression__sample_weight=w)
        return lambda x: model.predict_proba(columns(x.astype(np.float32), kind))[:, 1]

    def scores(self, model, fires):
        out = {}
        for j, r in enumerate(self.rows):
            if r["fire"] in fires:
                x, y, missed = self.data[j]
                out[j] = measure(model(x), y, missed)
        return out


def columns(x, kind):
    out = []
    for name in LINEAR[kind]:
        if name == "wind_along":
            out.append(x[:, COLUMN["wind"]] * x[:, COLUMN["cos_wind"]])
        else:
            out.append(x[:, COLUMN[name]])
    return np.stack(out, axis=1)


def by_fire(bench, scores, key, pick=None):
    """Mean over each fire's intervals of one score."""
    fire = {}
    for j, m in scores.items():
        v = m[key] if pick is None else m[key][pick]
        if not np.isnan(v):
            fire.setdefault(bench.rows[j]["fire"], []).append(v)
    return {f: float(np.mean(v)) for f, v in fire.items()}


def mean(values):
    return float(np.mean(list(values.values())))


def evaluate(bench, train_folds, test_fires, fold_of):
    """Every model, with settings and thresholds picked on the training folds only, scored on the test fires."""
    train_fires = {f for f in bench.fires if fold_of.get(f) in train_folds}
    out, chosen = {}, {}
    for kind, settings in (("disc", [None]), ("wind_ellipse", [None]), ("persistence", [None]), ("engine_frozen", [None]),
                           ("engine_fitted", ENGINE), ("trees", TREES)):
        inner = []
        for setting in settings:
            if kind.startswith("engine"):
                k = ENGINE.index(setting or (1.0, 1.0))
                inner.append({j: {**r["engine"][k], "iou": np.array(r["engine"][k]["iou"])}
                              for j, r in enumerate(bench.rows) if r["fire"] in train_fires})
                continue
            held = {}
            for g in train_folds:
                key = (kind, str(setting), frozenset(train_folds) - {g})
                if key not in bench.memo:
                    bench.memo[key] = bench.fit(kind, setting, {f for f in bench.fires if fold_of.get(f) in key[2]})
                held.update(bench.scores(bench.memo[key], {f for f in bench.fires if fold_of.get(f) == g}))
            inner.append(held)
        best = min(range(len(settings)), key=lambda k: mean(by_fire(bench, inner[k], "brier")))
        threshold = int(np.argmax([mean(by_fire(bench, inner[best], "iou", t)) for t in range(len(THRESHOLDS))]))
        if kind.startswith("engine"):
            k = ENGINE.index(settings[best] or (1.0, 1.0))
            scores = {j: {**r["engine"][k], "iou": np.array(r["engine"][k]["iou"])}
                      for j, r in enumerate(bench.rows) if r["fire"] in test_fires}
        else:
            scores = bench.scores(bench.fit(kind, settings[best], train_fires), test_fires)
        out[kind] = {j: {**m, "iou": float(m["iou"][threshold])} for j, m in scores.items()}
        chosen[kind] = {"setting": settings[best], "threshold": float(THRESHOLDS[threshold])}
    out["no_growth"] = {j: measure(np.zeros(len(bench.data[j][1])), bench.data[j][1], bench.data[j][2])
                        for j, r in enumerate(bench.rows) if r["fire"] in test_fires}
    out["no_growth"] = {j: {**m, "iou": 0.0} for j, m in out["no_growth"].items()}
    return out, chosen


def skill(bench, scores, fires):
    b, z = by_fire(bench, scores, "brier"), by_fire(bench, scores, "brier0")
    return 1 - float(np.mean([b[f] for f in fires]) / np.mean([z[f] for f in fires]))


def summary(bench, scores):
    fires = sorted({bench.rows[j]["fire"] for j in scores})
    ratio = {j: {**m, "ratio": m["area"] / m["new"], "off": abs(np.log(max(m["area"] / m["new"], 1e-3)))} for j, m in scores.items()}
    return {"fires": len(fires), "intervals": len(scores), "iou": round(mean(by_fire(bench, scores, "iou")), 4),
            "brier": round(mean(by_fire(bench, scores, "brier")), 5), "brier_skill": round(skill(bench, scores, fires), 4),
            "average_precision": round(mean(by_fire(bench, scores, "ap")), 4),
            "median_area_ratio": round(float(np.median([m["ratio"] for m in ratio.values()])), 3),
            "median_abs_log_area_ratio": round(float(np.median([m["off"] for m in ratio.values()])), 3)}


def compare(bench, a, b):
    """Gain of model a over b: mean per-fire IoU and Brier skill, with 95% ranges redrawing whole groups."""
    fires = sorted({bench.rows[j]["fire"] for j in a})
    ia, ib = by_fire(bench, a, "iou"), by_fire(bench, b, "iou")
    ba, bb, z = (by_fire(bench, s, k) for s, k in ((a, "brier"), (b, "brier"), (a, "brier0")))
    scale = np.mean([z[f] for f in fires])
    group = [bench.group[f] for f in fires]
    iou = [ia[f] - ib[f] for f in fires]
    brier = [(bb[f] - ba[f]) / scale for f in fires]
    return {"iou_gain": round(float(np.mean(iou)), 4), "iou_gain_95": gain_range(iou, group),
            "brier_skill_gain": round(float(np.mean(brier)), 4), "brier_skill_gain_95": gain_range(brier, group),
            "fires_better_iou": sum(g > 0 for g in iou), "fires_worse_iou": sum(g < 0 for g in iou)}


def run(mode):
    began = time.time()
    bench = Bench(mode)
    bench.memo = {}
    every = {}
    picked = []
    for f in range(FOLDS):
        out, chosen = evaluate(bench, [g for g in range(FOLDS) if g != f], {n for n in bench.fires if bench.fold[n] == f}, bench.fold)
        picked.append(chosen)
        for kind, scores in out.items():
            every.setdefault(kind, {}).update(scores)
        print("fold", f, round(time.time() - began), "s", flush=True)

    early = {n for n in bench.fires if bench.year[n] <= 2021}
    folds = deal({n: bench.group[n] for n in early}, {n: 1 for n in early})
    bench.memo = {}
    late, _ = evaluate(bench, list(range(FOLDS)), set(bench.fires) - early, folds)

    simple = max(("disc", "wind_ellipse", "persistence", "engine_frozen"), key=lambda k: summary(bench, every[k])["brier_skill"])
    result = {"mode": mode, "label": "development evidence, archived replay", "fires": len(bench.fires), "intervals": len(bench.rows),
              "groups": len(set(bench.group.values())), "best_simple": simple, "chosen_by_fold": picked,
              "all": {k: summary(bench, v) for k, v in every.items()},
              "temporal_2022_on": {k: summary(bench, v) for k, v in late.items()},
              "against_best_simple": {k: compare(bench, every[k], every[simple]) for k in ("engine_fitted", "trees")},
              "against_best_simple_temporal": {k: compare(bench, late[k], late[simple]) for k in ("engine_fitted", "trees")},
              "by_horizon_h": {f"{a}-{b}": {k: summary(bench, {j: m for j, m in v.items() if a < bench.rows[j]["h"] <= b})
                                            for k, v in every.items()} for a, b in ((0, 1), (1, 3), (3, 12), (12, 24))},
              "wall_s": round(time.time() - began)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"results_{mode}.json").write_text(json.dumps(result, indent=1))
    (OUT / f"rows_{mode}.json").write_text(json.dumps({k: {f"{bench.rows[j]['fire']}__{bench.rows[j]['i']}":
                                                           {a: round(float(b), 6) for a, b in m.items()} for j, m in v.items()}
                                                       for k, v in every.items()}))
    print(json.dumps({k: result[k] for k in ("fires", "intervals", "groups", "best_simple", "all", "temporal_2022_on",
                                             "against_best_simple", "against_best_simple_temporal", "wall_s")}, indent=1))


if __name__ == "__main__":
    mode = "perfect" if "perfect" in sys.argv else "issue"
    cache(mode) if sys.argv[1] == "cache" else run(mode)
