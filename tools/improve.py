"""A7b of docs/tracks/PROTOCOL.md: tree variants on the same nested folds, then leave-one-year-out.

PYTHONPATH=. python tools/improve.py     (after `tools/benchmark.py cache`)
"""
import json
import time
from datetime import datetime

import numpy as np
from sklearn.isotonic import IsotonicRegression

from tools import benchmark as B
from tools import progression as P

SMALL, LARGE = dict(max_leaf_nodes=15, max_iter=200), dict(max_leaf_nodes=63, max_iter=300)
WIDE = len(P.FEATURES)
VARIANTS = {"V0": ([SMALL, dict(max_leaf_nodes=31, max_iter=200)], False),
            "V1": ([{**SMALL, "columns": WIDE}, {"max_leaf_nodes": 31, "max_iter": 200, "columns": WIDE}], False),
            "V2": ([{**LARGE, "columns": WIDE}], False),
            "V3": ([{**SMALL, "columns": WIDE}, {"max_leaf_nodes": 31, "max_iter": 200, "columns": WIDE}], True)}


def fit(bench, setting, fires):
    key = (json.dumps(setting), frozenset(fires))
    if key not in bench.memo:
        bench.memo[key] = bench.fit("trees", setting, fires)
    return bench.memo[key]


def nested(bench, settings, recalibrate, folds_in, test_fires, fold_of):
    """One outer fold: pick setting, recalibration and threshold on inner out-of-fold forecasts, then score the test fires."""
    fires_of = lambda folds: {f for f in bench.fires if fold_of.get(f) in folds}
    held = []
    for setting in settings:
        chances = {}
        for g in folds_in:
            model = fit(bench, setting, fires_of(set(folds_in) - {g}))
            chances.update({j: model(bench.data[j][0]).astype(np.float32) for j, r in enumerate(bench.rows)
                            if fold_of.get(r["fire"]) == g})
        held.append(chances)
    brier = lambda chances: B.mean(B.by_fire(bench, {j: {"brier": float(np.mean((p - bench.data[j][1]) ** 2))}
                                                     for j, p in chances.items()}, "brier"))
    best = min(range(len(settings)), key=lambda k: brier(held[k]))
    chances, curve = held[best], None
    if recalibrate:
        rng = np.random.default_rng(0)
        p, y, w = [], [], []
        for j, value in chances.items():
            take = rng.choice(len(value), min(3000, len(value)), replace=False)
            share = 1 / sum(r["fire"] == bench.rows[j]["fire"] for r in bench.rows)
            p.append(value[take]), y.append(bench.data[j][1][take])
            w.append(np.full(len(take), share / len(take)))
        p, y, w = map(np.concatenate, (p, y, w))
        curve = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(p, y, sample_weight=w * len(w) / w.sum())
        chances = {j: curve.predict(v) for j, v in chances.items()}
    inner = {j: B.measure(p, bench.data[j][1], bench.data[j][2]) for j, p in chances.items()}
    threshold = int(np.argmax([B.mean(B.by_fire(bench, inner, "iou", t)) for t in range(len(B.THRESHOLDS))]))
    model = fit(bench, settings[best], fires_of(set(folds_in)))
    out = {}
    for j, r in enumerate(bench.rows):
        if r["fire"] in test_fires:
            x, y, missed = bench.data[j]
            p = model(x)
            m = B.measure(curve.predict(p) if curve else p, y, missed)
            out[j] = {**m, "iou": float(m["iou"][threshold])}
    return out, {"setting": settings[best], "threshold": float(B.THRESHOLDS[threshold])}


def main():
    began = time.time()
    bench = B.Bench("issue")
    bench.memo = {}
    scores, picks = {}, {}
    for name, (settings, recalibrate) in VARIANTS.items():
        scores[name], picks[name] = {}, []
        for f in range(B.FOLDS):
            out, chosen = nested(bench, settings, recalibrate, [g for g in range(B.FOLDS) if g != f],
                                 {n for n in bench.fires if bench.fold[n] == f}, bench.fold)
            scores[name].update(out)
            picks[name].append(chosen)
        print(name, B.summary(bench, scores[name]), round(time.time() - began), "s", flush=True)
    best = max(VARIANTS, key=lambda n: B.summary(bench, scores[n])["brier_skill"])
    against = {n: B.compare(bench, scores[n], scores["V0"]) for n in VARIANTS if n != "V0"}
    adopt = best if best != "V0" and against[best]["brier_skill_gain_95"][0] > 0 and against[best]["iou_gain"] >= 0 else "V0"

    # Leave one year out. Settings are the ones most folds chose; recalibration uses inner years.
    settings, recalibrate = VARIANTS[adopt]
    common = max(picks[adopt], key=lambda c: sum(c["setting"] == d["setting"] for d in picks[adopt]))["setting"]
    years = sorted(set(bench.year.values()))
    start = {f: datetime.fromisoformat(P.load(f)["t0"]).date().isoformat() for f in bench.fires}
    loyo = {"trees": {}, "wind_ellipse": {}}
    for year in years:
        test = {f for f in bench.fires if bench.year[f] == year}
        train = set(bench.fires) - test
        inner_folds = B.deal({f: start[f] for f in train}, {f: 1 for f in train})
        curve = None
        if recalibrate:
            p, y, w = [], [], []
            rng = np.random.default_rng(0)
            for g in range(B.FOLDS):
                model = fit(bench, common, {f for f in train if inner_folds[f] != g})
                for j, r in enumerate(bench.rows):
                    if inner_folds.get(r["fire"]) == g:
                        x, truth, _ = bench.data[j]
                        take = rng.choice(len(truth), min(3000, len(truth)), replace=False)
                        p.append(model(x[take])), y.append(truth[take])
                        w.append(np.full(len(take), 1 / len(take) / sum(q["fire"] == r["fire"] for q in bench.rows)))
            p, y, w = map(np.concatenate, (p, y, w))
            curve = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(p, y, sample_weight=w * len(w) / w.sum())
        models = {"trees": fit(bench, common, train), "wind_ellipse": bench.fit("wind_ellipse", None, train)}
        for j, r in enumerate(bench.rows):
            if r["fire"] in test:
                x, y, missed = bench.data[j]
                for kind, model in models.items():
                    p = model(x)
                    m = B.measure(curve.predict(p) if curve and kind == "trees" else p, y, missed)
                    loyo[kind][j] = {**m, "iou": float(m["iou"][list(B.THRESHOLDS).index(.15)])}
    group = bench.group
    bench.group = start
    result = {"variants": {n: B.summary(bench, s) for n, s in scores.items()}, "against_V0_start_date_groups":
              {n: B.compare(bench, scores[n], scores["V0"]) for n in against}, "adopted": adopt, "chosen_by_fold": picks,
              "leave_one_year_out": {**{k: B.summary(bench, v) for k, v in loyo.items()},
                                     "gain": B.compare(bench, loyo["trees"], loyo["wind_ellipse"]),
                                     "by_year": {str(y): {k: B.summary(bench, {j: m for j, m in v.items()
                                                                               if bench.year[bench.rows[j]["fire"]] == y})
                                                          for k, v in loyo.items()} for y in years}}}
    bench.group = group
    result["against_V0"] = against
    result["wall_s"] = round(time.time() - began)
    (B.OUT / "improve.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({k: result[k] for k in ("against_V0", "adopted", "wall_s")}, indent=1))
    print({k: result["leave_one_year_out"][k] for k in ("trees", "wind_ellipse", "gain")})


if __name__ == "__main__":
    main()
