"""Benchmarks G and F of docs/tracks/PROTOCOL_P3.md on the development fires.

    PYTHONPATH=. python tools/benchmark.py cache G|F     features, truth and frozen-engine forecasts of every case
    PYTHONPATH=. python tools/benchmark.py run G|F       fit, pick and score; writes docs/tracks/evidence/P3/
"""
import json
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from hashlib import sha256

import numpy as np
from pyproj import Transformer
from scipy.ndimage import binary_dilation
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from fireline.engine import BASE, CELL, CHANCE, PARAMS, _spread
from fireline.snapshot import STEP
from tools import progression as P
from tools.evaluate import gain_range

CACHE = P.ROOT / "datasets" / "processed" / "bench"
OUT = P.ROOT / "docs" / "tracks" / "evidence" / "P3"
FOLDS, SEEDS, POSITIVES, NEGATIVES, BUFFER_KM = 5, 30, 300, 900, 10
THRESHOLDS = np.array([.01, .02, .05, .1, .15, .2, .25, .3, .35, .4, .45, .5, .6, .7])
BINS = np.array([0, .01, .03, .1, .2, .35, .5, .7, 1.01])
COLUMN = {n: k for k, n in enumerate(P.FEATURES)}
LINEAR = {"disc": ["log_d", "log_h"], "wind_ellipse": ["log_d", "log_h", "wind_along", "wind"], "persistence": ["log_need"]}
SIMPLE = ("disc", "wind_ellipse", "persistence", "engine_frozen")


def trees(columns):
    return [dict(max_leaf_nodes=n, max_iter=200, columns=columns) for n in (15, 31)]


# name -> (kind, settings, isotonic)
MODELS = {"disc": ("disc", [None], False), "wind_ellipse": ("wind_ellipse", [None], False),
          "persistence": ("persistence", [None], False), "engine_frozen": ("engine", [None], False),
          "V0": ("trees", trees(P.BASIC), False), "V1": ("trees", trees(len(P.FEATURES)), False),
          "V3": ("trees", trees(len(P.FEATURES)), True)}


def engine_chance(fire, known, h, wx, cells, far):
    """Share of frozen-engine fires that burn each candidate within h hours, from the burned area at issue time."""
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
                         BASE, CHANCE, CELL, STEP, False) <= end
    full = np.zeros(cells.shape)
    part = full[cut_out]
    part[:] = total[: part.shape[0], : part.shape[1]] / SEEDS
    return full[cells]


def measure(p, y, missed):
    """Scores of one case from the chances of its judged cells."""
    said = p[None, :] >= THRESHOLDS[:, None]
    both, n = (said & y).sum(axis=1), int(y.sum())
    union = said.sum(axis=1) + n + missed - both
    which = np.digitize(p, BINS) - 1
    return {"iou": both / np.maximum(union, 1) if n + missed else np.full(len(THRESHOLDS), np.nan),
            "called": said.sum(axis=1), "brier": float(np.mean((p - y) ** 2)), "brier0": float(y.mean()),
            "ap": float(average_precision_score(y, p)) if n else np.nan, "area": float(p.sum()), "new": n + missed,
            "cal": np.stack([np.bincount(which, v, len(BINS) - 1) for v in (p, y.astype(float), np.ones(len(p)))]) / len(p)}


def cache_one(args):
    name, bench = args
    growth_only = bench.split("_")[0] == "G"     # G, G_sealed: the growth benchmark
    assert growth_only or bench.split("_")[0] == "F", bench
    fire = P.load(name)
    rows = []
    for i, h in (P.intervals(fire) if growth_only else P.forecast_cases(fire)):
        known = P.state(fire, i)
        if not known["burned"].any():
            continue
        cells, far, near = P.candidates(fire, known, h)
        until = fire["times"][i + 1] if growth_only else known["t"] + 60 * h
        judged, y, missed = P.outcome(fire, until, cells, known["burned"])
        if not judged.any() or (growth_only and not y.sum() + missed):
            continue
        wx = P.weather(fire, known["t"])
        x = P.features(fire, h, cells, far, near, known, wx)
        key = f"{name}__{i}__{h:g}"
        np.savez(CACHE / bench / f"{key}.npz", x=x.astype(np.float16), judged=judged, y=y, missed=missed,
                 at=np.argwhere(cells).astype(np.int16))
        engine = measure(engine_chance(fire, known, h, wx, cells, far)[judged], y, missed)
        rows.append({"key": key, "fire": name, "h": h, "first": i == 0, "burned_ha": int(known["burned"].sum()),
                     "cells": len(x), "engine": {k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in engine.items()}})
    return rows


def cache(bench, names=None):
    (CACHE / bench).mkdir(parents=True, exist_ok=True)
    began = time.time()
    with ProcessPoolExecutor() as pool:
        rows = [r for part in pool.map(cache_one, [(n, bench) for n in names or P.names()]) for r in part]
    (CACHE / bench / "index.json").write_text(json.dumps(rows))
    print(len(rows), "cases,", sum(r["cells"] for r in rows), "candidate cells,", round(time.time() - began), "s")


def places(names):
    """First-map position (m), start date (day number), year and latitude of each fire."""
    out, to_deg = {}, Transformer.from_crs(32629, 4326, always_xy=True)
    for n in names:
        f = P.load(n)
        rows, cols = np.nonzero(f["arrival"] == f["times"][0])
        x, y = f["x0"] + 100 * cols.mean(), f["y1"] - 100 * rows.mean()
        start = datetime.fromisoformat(f["t0"])
        out[n] = {"x": float(x), "y": float(y), "day": start.date().toordinal(), "year": start.year,
                  "lat": to_deg.transform(x, y)[1]}
    return out


def purge(where, test, pool, km):
    """The fires of `pool` that neither started within a day of, nor within `km` of, any test fire."""
    return {a for a in pool - test
            if all(abs(where[a]["day"] - where[b]["day"]) > 1 and
                   np.hypot(where[a]["x"] - where[b]["x"], where[a]["y"] - where[b]["y"]) > 1000 * km for b in test)}


def deal(where, size_of):
    """Whole start dates to FOLDS folds, most cases first, ties in an order fixed by a hash."""
    days = {}
    for n in size_of:
        days.setdefault(where[n]["day"], []).append(n)
    size, out = [0] * FOLDS, {}
    for d in sorted(days, key=lambda d: (-sum(size_of[n] for n in days[d]), sha256(str(d).encode()).hexdigest())):
        f = size.index(min(size))
        size[f] += sum(size_of[n] for n in days[d])
        out.update({n: f for n in days[d]})
    return out


class Bench:
    def __init__(self, name):
        self.dir = CACHE / name
        self.rows, self.data, self.memo, self.said = [], [], {}, {}
        self.add(json.loads((self.dir / "index.json").read_text()))
        self.fires = {r["fire"] for r in self.rows}
        self.where = places(sorted(self.fires))
        self.fold = deal(self.where, {f: sum(r["fire"] == f for r in self.rows) for f in sorted(self.fires)})

    def add(self, rows):
        rng = np.random.default_rng(len(self.rows))
        count = {}
        for r in rows:
            count[r["fire"]] = count.get(r["fire"], 0) + 1
        for r in rows:
            with np.load(self.dir / f"{r['key']}.npz") as z:
                d = {k: z[k] for k in z.files}
            r["weight"] = 1 / count[r["fire"]]
            r["engine"] = {k: np.array(v) if isinstance(v, list) else v for k, v in r["engine"].items()}
            judged = np.flatnonzero(d["judged"])
            take, weight = [], []
            for flag, most in ((True, POSITIVES), (False, NEGATIVES)):   # keep each case's share of burned cells
                k = np.flatnonzero(d["y"] == flag)
                if len(k):
                    pick = rng.choice(k, min(most, len(k)), replace=False)
                    take.append(pick)
                    weight.append(np.full(len(pick), r["weight"] * len(k) / len(d["y"]) / len(pick)))
            take = np.concatenate(take)
            d["train"] = (d["x"][judged[take]], d["y"][take], np.concatenate(weight))
            self.rows.append(r)
            self.data.append(d)

    def cases(self, fires):
        return [j for j, r in enumerate(self.rows) if r["fire"] in fires]

    def fit(self, kind, setting, fires):
        key = (kind, json.dumps(setting), frozenset(fires))
        if key in self.memo:
            return self.memo[key]
        x, y, w = (np.concatenate([self.data[j]["train"][k] for j in self.cases(fires)]) for k in range(3))
        x, w = x.astype(np.float32), w * len(w) / w.sum()
        if kind == "trees":
            setting = dict(setting)
            used = setting.pop("columns")
            model = HistGradientBoostingClassifier(**setting, learning_rate=0.05, min_samples_leaf=200, l2_regularization=5.0,
                                                   early_stopping=False, random_state=0, categorical_features=[COLUMN["fuel"]])
            model.fit(x[:, :used], y, sample_weight=w)
            made = lambda x: model.predict_proba(x[:, :used].astype(np.float32))[:, 1]
        else:
            model = make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(max_iter=2000, C=10.0))
            model.fit(columns(x, kind), y, logisticregression__sample_weight=w)
            made = lambda x: model.predict_proba(columns(x.astype(np.float32), kind))[:, 1]
        self.memo[key] = made
        return made

    def chances(self, model, j):
        """Chances of the judged cells of case j. The model sees every candidate; the mask comes after."""
        if (model, j) not in self.said:
            self.said[model, j] = model(self.data[j]["x"])[self.data[j]["judged"]].astype(np.float32)
        return self.said[model, j]


def columns(x, kind):
    return np.stack([x[:, COLUMN[name]] for name in LINEAR[kind]], axis=1)


def by_fire(bench, scores, key, pick=None):
    """Mean over each fire's cases of one score."""
    fire = {}
    for j, m in scores.items():
        v = m[key] if pick is None else m[key][pick]
        if not np.isnan(v):
            fire.setdefault(bench.rows[j]["fire"], []).append(v)
    return {f: float(np.mean(v)) for f, v in fire.items()}


def mean(values):
    return float(np.mean(list(values.values()))) if values else float("nan")


def split_run(bench, name, pool, test, km=BUFFER_KM, settings=None):
    """Fit and pick on `pool` minus everything near the test fires, then score the test fires. Returns (scores, choice)."""
    kind, default, isotonic = MODELS[name]
    settings = settings or default
    pool = purge(bench.where, test, pool, km)
    if kind == "engine":
        held = [{j: bench.rows[j]["engine"] for j in bench.cases(pool)}]
    else:
        held = []
        for setting in settings:
            chances = {}
            for g in sorted({bench.fold[f] for f in pool}):
                inner = {f for f in pool if bench.fold[f] == g}
                model = bench.fit(kind, setting, purge(bench.where, inner, pool, km))
                chances.update({j: bench.chances(model, j) for j in bench.cases(inner)})
            held.append(chances)
    truth = lambda j: (bench.data[j]["y"], int(bench.data[j]["missed"]))
    best, curve = 0, None
    if len(settings) > 1:
        brier = [mean(by_fire(bench, {j: {"b": float(np.mean((p - truth(j)[0]) ** 2))} for j, p in h.items()}, "b")) for h in held]
        best = int(np.argmin(brier))
    inner = held[best]
    if kind != "engine":
        if isotonic:
            rng = np.random.default_rng(0)
            p, y, w = [], [], []
            for j, value in inner.items():
                take = rng.choice(len(value), min(3000, len(value)), replace=False)
                p.append(value[take]), y.append(truth(j)[0][take])
                w.append(np.full(len(take), bench.rows[j]["weight"] / len(take)))
            p, y, w = map(np.concatenate, (p, y, w))
            curve = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(p, y, sample_weight=w * len(w) / w.sum())
            inner = {j: curve.predict(v) for j, v in inner.items()}
        inner = {j: measure(p, *truth(j)) for j, p in inner.items()}
    threshold = int(np.argmax([mean(by_fire(bench, inner, "iou", t)) for t in range(len(THRESHOLDS))]))
    model = None if kind == "engine" else bench.fit(kind, settings[best], pool)
    out = {}
    for j in bench.cases(test):
        if kind == "engine":
            m = bench.rows[j]["engine"]
        else:
            p = bench.chances(model, j)
            p = curve.predict(p) if curve else p
            m = measure(p, *truth(j))
        out[j] = {**m, "iou": float(m["iou"][threshold]), "best_iou": float(np.max(m["iou"])),
                  "called": int(m["called"][threshold])}
        if kind != "engine" and 0 < m["new"] < 20:
            out[j].update(small(bench, j, p >= THRESHOLDS[threshold]))
    return out, {"setting": settings[best], "threshold": float(THRESHOLDS[threshold]), "training_fires": len(pool)}


def small(bench, j, said):
    """For little new growth: precision, recall and IoU allowing one cell of position error."""
    d = bench.data[j]
    at = d["at"][d["judged"]]
    at = at - at.min(axis=0) + 1
    a, b = (np.zeros(at.max(axis=0) + 2, bool) for _ in range(2))
    a[tuple(at[said].T)], b[tuple(at[d["y"]].T)] = True, True
    around = np.ones((3, 3), bool)
    hit, false, lost = (a & binary_dilation(b, around)).sum(), (a & ~binary_dilation(b, around)).sum(), \
        (b & ~binary_dilation(a, around)).sum() + int(d["missed"])
    both, n = int((said & d["y"]).sum()), int(d["y"].sum()) + int(d["missed"])
    return {"precision": both / max(int(said.sum()), 1), "recall": both / n, "iou_one_cell": float(hit / max(hit + false + lost, 1)),
            "base_rate": float(d["y"].mean())}


def skill(bench, scores, fires=None):
    b, z = by_fire(bench, scores, "brier"), by_fire(bench, scores, "brier0")
    return 1 - float(np.mean(list(b.values())) / np.mean(list(z.values())))


def summary(bench, scores, detail=True):
    if not scores:
        return {"cases": 0}
    grew = {j: m for j, m in scores.items() if m["new"]}
    ratio = [m["area"] / m["new"] for m in grew.values()]
    cal = {}
    for j, m in scores.items():
        cal.setdefault(bench.rows[j]["fire"], []).append(m["cal"])
    cal = np.mean([np.mean(v, axis=0) for v in cal.values()], axis=0)
    said, happened, share = cal[0] / np.maximum(cal[2], 1e-12), cal[1] / np.maximum(cal[2], 1e-12), cal[2] / cal[2].sum()
    out = {"fires": len({bench.rows[j]["fire"] for j in scores}), "cases": len(scores), "growth_cases": len(grew),
           "iou": round(mean(by_fire(bench, grew, "iou")), 4), "brier": round(mean(by_fire(bench, scores, "brier")), 5),
           "brier_skill": round(skill(bench, scores), 4), "average_precision": round(mean(by_fire(bench, grew, "ap")), 4),
           "median_area_ratio": round(float(np.median(ratio)), 3) if ratio else None,
           "median_abs_log_area_ratio": round(float(np.median(np.abs(np.log(np.maximum(ratio, 1e-3))))), 3) if ratio else None,
           "calibration_error": round(float((share * np.abs(said - happened)).sum()), 5)}
    if detail:
        out["calibration_said_happened_share"] = [[round(float(v), 4) for v in row] for row in zip(said, happened, share) if row[2]]
        quiet = [m for m in scores.values() if not m["new"]]
        if quiet and grew:
            out["quiet"] = {"cases": len(quiet), "median_expected_ha": round(float(np.median([m["area"] for m in quiet])), 2),
                            "share_with_a_cell_called": round(float(np.mean([m["called"] > 0 for m in quiet])), 3),
                            "growth_auc": round(float(roc_auc_score([bool(m["new"]) for m in scores.values()],
                                                                    [m["area"] for m in scores.values()])), 4)}
    return out


def compare(bench, a, b):
    """Gain of model a over b per fire, with 95% ranges redrawing whole start dates."""
    ia, ib = by_fire(bench, a, "iou"), by_fire(bench, b, "iou")
    ba, bb, z = (by_fire(bench, s, k) for s, k in ((a, "brier"), (b, "brier"), (a, "brier0")))
    scale = np.mean(list(z.values()))
    iou, brier = [ia[f] - ib[f] for f in sorted(ia)], [(bb[f] - ba[f]) / scale for f in sorted(ba)]
    day = lambda fires: [bench.where[f]["day"] for f in sorted(fires)]
    return {"iou_gain": round(float(np.mean(iou)), 4), "iou_gain_95": gain_range(iou, day(ia)),
            "brier_skill_gain": round(float(np.mean(brier)), 4), "brier_skill_gain_95": gain_range(brier, day(ba)),
            "fires_better_iou": sum(g > 0 for g in iou), "fires_worse_iou": sum(g < 0 for g in iou)}


def strata(bench, scores):
    """By what is known at issue time, and new growth under 20 ha by the truth, for diagnosis."""
    bands = {"burned under 50 ha": lambda r, m: r["burned_ha"] < 50, "burned 50 to 500 ha": lambda r, m: 50 <= r["burned_ha"] < 500,
             "burned over 500 ha": lambda r, m: r["burned_ha"] >= 500, "first map": lambda r, m: r["first"],
             "later maps": lambda r, m: not r["first"]}
    out = {label: {n: summary(bench, {j: m for j, m in s.items() if keep(bench.rows[j], m)}, False) for n, s in scores.items()}
           for label, keep in bands.items()}
    out["new growth under 20 ha"] = {}
    for n, s in scores.items():
        little = {j: m for j, m in s.items() if "precision" in m}
        if little:
            out["new growth under 20 ha"][n] = {"cases": len(little), **{k: round(mean(by_fire(bench, little, k)), 4) for k in
                                                ("base_rate", "precision", "recall", "iou", "iou_one_cell", "best_iou", "ap")}}
    return out


def outer(bench, name, km=BUFFER_KM, settings=None):
    scores, picks = {}, []
    for f in range(FOLDS):
        test = {n for n in bench.fires if bench.fold[n] == f}
        out, choice = split_run(bench, name, bench.fires, test, km, settings)
        scores.update(out)
        picks.append(choice)
    return scores, picks


def saved(bench, label, make):
    """Keep each finished step on disk, so an interrupted run goes on where it stopped. A change of code or cases starts over."""
    source = b"".join(p.read_bytes() for p in (P.ROOT / "tools" / "benchmark.py", P.ROOT / "tools" / "progression.py",
                                                bench.dir / "index.json"))
    path = bench.dir / f"step_{sha256(source).hexdigest()[:12]}_{label}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())      # written by this program only
    out = make()
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(pickle.dumps(out))
    tmp.rename(path)
    print("saved", label, flush=True)
    return out


def run(which):
    began = time.time()
    bench = Bench(which)
    scores, picks = {}, {}
    for name in MODELS:
        scores[name], picks[name] = saved(bench, name, lambda: outer(bench, name))
        s = summary(bench, scores[name], False)
        print(name, "iou", s["iou"], "skill", s["brier_skill"], "area", s["median_area_ratio"], round(time.time() - began), "s", flush=True)
    zero = {j: {**measure(np.zeros(len(d["y"])), d["y"], int(d["missed"])), "iou": 0.0 if d["y"].sum() + d["missed"] else np.nan,
                "called": 0} for j, d in enumerate(bench.data)}
    result = {"benchmark": which, "label": "development evidence, archived replay", "fires": len(bench.fires), "cases": len(bench.rows),
              "buffer_km": BUFFER_KM, "choices_by_fold": picks,
              "all": {**{n: summary(bench, s) for n, s in scores.items()}, "no_growth": summary(bench, zero)},
              "against_V0": {n: compare(bench, scores[n], scores["V0"]) for n in ("V1", "V3")},
              "against_simple": {n: {s: compare(bench, scores[n], scores[s]) for s in SIMPLE} for n in ("V0", "V1", "V3")},
              "strata": strata(bench, scores),
              "by_horizon_h": {f"{a}-{b}": {n: summary(bench, {j: m for j, m in s.items() if a < bench.rows[j]["h"] <= b}, False)
                                            for n, s in scores.items()} for a, b in ((0, 1), (1, 3), (3, 6), (6, 12), (12, 24))}}
    OUT.mkdir(parents=True, exist_ok=True)

    def save():
        result["wall_s"] = round(time.time() - began)
        (OUT / f"results_{which}.json").write_text(json.dumps(result, indent=1))

    save()
    if which == "F":
        best = max(("V0", "V1", "V3"), key=lambda n: skill(bench, scores[n]))
        g = json.loads((OUT / "results_G.json").read_text())
        adopted = best if best != "V0" and result["against_V0"][best]["brier_skill_gain_95"][0] > 0 \
            and g["all"][best]["iou"] >= g["all"]["V0"]["iou"] else "V0"
        result["adopted"] = adopted
        chosen = [c["setting"] for c in picks[adopted]]
        setting = [max(chosen, key=chosen.count)]
        secondary = {}
        names = (adopted, *SIMPLE)
        fixed = {n: setting if n == adopted else None for n in names}
        later = {n: {} for n in names}
        for year in range(2019, 2025):
            past = {f for f in bench.fires if bench.where[f]["year"] < year}
            now = {f for f in bench.fires if bench.where[f]["year"] == year}
            for n in names:
                later[n].update(saved(bench, f"year{year}_{n}", lambda: split_run(bench, n, past, now, settings=fixed[n])[0]))
        secondary["forward_in_time"] = later
        away = {n: {} for n in names}
        for low, high in ((40.8, 90), (39.2, 40.8), (-90, 39.2)):
            now = {f for f in bench.fires if low <= bench.where[f]["lat"] < high}
            for n in names:
                away[n].update(saved(bench, f"band{low}_{n}", lambda: split_run(bench, n, bench.fires, now, settings=fixed[n])[0]))
        secondary["latitude_band_out"] = away
        secondary["buffer_30_km"] = {n: saved(bench, f"buffer30_{n}", lambda: outer(bench, n, 30, fixed[n])[0]) for n in names}
        result["secondary"] = {k: {"all": {n: summary(bench, s) for n, s in v.items()},
                                   "gain_over": {s: compare(bench, v[adopted], v[s]) for s in SIMPLE}} for k, v in secondary.items()}
        ratio = result["all"][adopted]["median_area_ratio"]
        forward = result["secondary"]["forward_in_time"]["gain_over"]
        result["go_checks"] = {
            "brier range above 0 over each simple model (F)": all(c["brier_skill_gain_95"][0] > 0 for c in result["against_simple"][adopted].values()),
            "iou range above 0 over each simple model (F)": all(c["iou_gain_95"][0] > 0 for c in result["against_simple"][adopted].values()),
            "brier range above 0 over each simple model (G)": all(c["brier_skill_gain_95"][0] > 0 for c in g["against_simple"][adopted].values()),
            "iou range above 0 over each simple model (G)": all(c["iou_gain_95"][0] > 0 for c in g["against_simple"][adopted].values()),
            "median expected area ratio 0.67 to 1.5": 0.67 <= ratio <= 1.5,
            "both gains above 0 forward in time": all(c["iou_gain"] > 0 and c["brier_skill_gain"] > 0 for c in forward.values())}
        save()
        print(json.dumps({k: result[k] for k in ("adopted", "go_checks", "wall_s")}, indent=1))


if __name__ == "__main__":
    cache(sys.argv[2]) if sys.argv[1] == "cache" else run(sys.argv[2])
