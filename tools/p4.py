"""P4 of docs/tracks/PROTOCOL_P4.md: whether it grows, how much, and where. Development fires only.

    PYTHONPATH=. datasets/raw/.venv/bin/python tools/p4.py run      after `label_audit.py` and P3's benchmark F cache
"""
import json
import pickle
import sys
import time

import numpy as np
from scipy.special import expit, logit
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from tools import benchmark as B
from tools import progression as P

OUT = P.ROOT / "docs" / "tracks" / "evidence" / "P4"
SHARED = ["wind", "gust", "temp", "humidity", "dead_moisture", "days_since_rain", "rain_30d", "hour_sin", "hour_cos", "log_h",
          "log_area", "log_speed", "log_growth", "age_h", "fosberg", "fresh_share"]     # the same for every cell of a case
OTHERS = ("disc", "wind_ellipse", "persistence", "engine_frozen", "V0")
PRODUCT = ("disc", "wind_ellipse", "persistence", "engine_frozen")


def case_features(bench):
    """One row per case, from the cached cell features and the times of the maps up to the issue time."""
    fires, out = {}, []
    for r, d in zip(bench.rows, bench.data):
        fire = fires.setdefault(r["fire"], P.load(r["fire"]))
        i = int(r["key"].split("__")[1])
        x = d["x"]
        shared = [float(x[0, B.COLUMN[n]]) for n in SHARED]
        since = (fire["times"][i] - fire["times"][i - 1]) / 60 if i else np.nan
        around = [float(x[:, B.COLUMN[n]].astype(np.float32).mean()) for n in ("open_share", "density")]
        out.append([*shared, since, float(i == 0), *around])
    return np.array(out, float)


class Parts:
    def __init__(self, bench, dropped):
        self.bench = bench
        self.x = case_features(bench)
        self.new = np.array([int(d["y"].sum()) + int(d["missed"]) for d in bench.data])
        self.usable = np.array([r["key"] not in dropped for r in bench.rows])
        self.memo = {}

    def fit(self, fires):
        key = frozenset(fires)
        if key in self.memo:
            return self.memo[key]
        bench = self.bench
        cases = [j for j in bench.cases(fires) if self.usable[j]]
        grew = [j for j in cases if self.new[j]]
        weight = np.array([bench.rows[j]["weight"] for j in cases])
        growth = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), LogisticRegression(C=1.0, max_iter=2000))
        growth.fit(self.x[cases], self.new[cases] > 0, logisticregression__sample_weight=weight * len(weight) / weight.sum())
        w = np.array([bench.rows[j]["weight"] for j in grew])
        w = w * len(w) / w.sum()
        area = make_pipeline(SimpleImputer(add_indicator=True), StandardScaler(), Ridge(alpha=1.0))
        target = np.log(self.new[grew])
        area.fit(self.x[grew], target, ridge__sample_weight=w)
        smear = float(np.average(np.exp(target - area.predict(self.x[grew])), weights=w))
        x, y, weight = (np.concatenate([bench.data[j]["train"][k] for j in grew]) for k in range(3))
        where = HistGradientBoostingClassifier(max_leaf_nodes=15, max_iter=200, learning_rate=0.05, min_samples_leaf=200,
                                               l2_regularization=5.0, early_stopping=False, random_state=0,
                                               categorical_features=[B.COLUMN["fuel"]])
        where.fit(x[:, :P.BASIC].astype(np.float32), y, sample_weight=weight * len(weight) / weight.sum())
        self.memo[key] = growth, area, smear, where
        return self.memo[key]

    def forecast(self, models, j, with_area=True):
        """Chances of every candidate of case j, the chance it grows at all and the area expected if it does."""
        growth, area, smear, where = models
        g = float(growth.predict_proba(self.x[j:j + 1])[0, 1])
        q = where.predict_proba(self.bench.data[j]["x"][:, :P.BASIC].astype(np.float32))[:, 1]
        ha = float(np.exp(area.predict(self.x[j:j + 1])[0]) * smear)
        if with_area:
            q = shift(q, min(ha, 0.9 * len(q)))
        return (g * q).astype(np.float32), g, ha


def shift(q, total):
    """Chances moved by one amount in log-odds so that they add up to `total` cells."""
    z = logit(np.clip(q, 1e-7, 1 - 1e-7))
    low, high = -30.0, 30.0
    for _ in range(50):
        middle = (low + high) / 2
        low, high = (middle, high) if expit(z + middle).sum() < total else (low, middle)
    return expit(z + (low + high) / 2)


def split_run(parts, pool, test, with_area):
    """Fit on `pool` minus everything near the test fires, pick the cell threshold on inner folds, score the test fires."""
    bench = parts.bench
    pool = B.purge(bench.where, test, pool, B.BUFFER_KM)
    truth = lambda j: (bench.data[j]["y"], int(bench.data[j]["missed"]))
    inner = {}
    for g in sorted({bench.fold[f] for f in pool}):
        held = {f for f in pool if bench.fold[f] == g}
        models = parts.fit(B.purge(bench.where, held, pool, B.BUFFER_KM))
        for j in bench.cases(held):
            if parts.usable[j]:
                p = parts.forecast(models, j, with_area)[0][bench.data[j]["judged"]]
                inner[j] = B.measure(p, *truth(j))
    threshold = int(np.argmax([B.mean(B.by_fire(bench, inner, "iou", t)) for t in range(len(B.THRESHOLDS))]))
    models = parts.fit(pool)
    out = {}
    for j in bench.cases(test):
        p, g, ha = parts.forecast(models, j, with_area)
        p = p[bench.data[j]["judged"]]
        m = B.measure(p, *truth(j))
        out[j] = {**m, "iou": float(m["iou"][threshold]), "called": int(m["called"][threshold]), "growth": g, "area_if": ha}
    return out, float(B.THRESHOLDS[threshold])


def report(parts, scores):
    bench = parts.bench
    s = B.summary(bench, scores, detail=False)
    grew = {j: m for j, m in scores.items() if m["new"]}
    quiet = {j: m for j, m in scores.items() if not m["new"]}
    s["missed_growth"] = round(B.mean(B.by_fire(bench, {j: {"v": float(m["called"] == 0)} for j, m in grew.items()}, "v")), 3)
    s["quiet_cases"] = len(quiet)
    s["false_alarm_share"] = round(float(np.mean([m["called"] > 0 for m in quiet.values()])), 3) if quiet else None
    s["quiet_median_expected_ha"] = round(float(np.median([m["area"] for m in quiet.values()])), 1) if quiet else None
    s["growth_auc"] = round(float(roc_auc_score([bool(m["new"]) for m in scores.values()], [m["area"] for m in scores.values()])), 3) \
        if quiet and grew else None
    little = [m for m in grew.values() if m["new"] < 20]
    if little:
        s["new_under_20ha"] = {"cases": len(little), "iou": round(float(np.mean([m["iou"] for m in little])), 4),
                               "median_expected_over_mapped": round(float(np.median([m["area"] / m["new"] for m in little])), 1)}
    if all("growth" in m for m in scores.values()) and quiet and grew:
        y = np.array([bool(m["new"]) for m in scores.values()], float)
        g = np.array([m["growth"] for m in scores.values()])
        s["growth_chance"] = {"auc": round(float(roc_auc_score(y, g)), 3), "brier": round(float(np.mean((g - y) ** 2)), 4),
                              "brier_of_base_rate": round(float(y.mean() * (1 - y.mean())), 4)}
    return s


def saved(name):
    return pickle.loads(next((B.CACHE / "F").glob("step_" + "?" * 12 + f"_{name}.pkl")).read_bytes())


def main():
    began = time.time()
    audit = json.loads((OUT / "label_audit.json").read_text())["cases"]
    bench = B.Bench("F")
    tier = {c["key"]: c for c in audit}
    assert {r["key"] for r in bench.rows} == set(tier), "the audit and the cached cases differ"
    dropped = {c["key"] for c in audit if not c["grew"] and c["satellite"] == "new ground"}
    parts = Parts(bench, dropped)

    scores = {n: saved(n)[0] for n in OTHERS}
    picks = {}
    for name, with_area in (("P4", True), ("P4_no_area", False)):
        scores[name], picks[name] = {}, []
        for f in range(B.FOLDS):
            test = {n for n in bench.fires if bench.fold[n] == f}
            out, threshold = split_run(parts, bench.fires, test, with_area)
            scores[name].update(out)
            picks[name].append(threshold)
            print(name, "fold", f, "threshold", threshold, round(time.time() - began), "s", flush=True)

    keep = {j for j, r in enumerate(bench.rows) if parts.usable[j]}
    on = lambda s, cases: {j: m for j, m in s.items() if j in cases}
    record = lambda label: {j for j, r in enumerate(bench.rows) if tier[r["key"]]["grew"] or tier[r["key"]]["record"] == label}
    result = {"label": "development evidence, archived replay, quiet labels unverified", "cases": len(bench.rows),
              "primary_cases": len(keep), "contradicted_quiet_dropped": len(dropped), "thresholds": picks,
              "primary": {n: report(parts, on(s, keep)) for n, s in scores.items()},
              "full_p3_set": {n: report(parts, s) for n, s in scores.items()},
              "quiet_inside_record_only": {n: report(parts, on(s, keep & record("inside record"))) for n, s in scores.items()},
              "gain_of_P4_over": {o: B.compare(bench, on(scores["P4"], keep), on(scores[o], keep)) for o in (*OTHERS, "P4_no_area")}}

    forward = {n: {} for n in (*OTHERS, "P4")}
    for year in range(2019, 2025):
        past = {f for f in bench.fires if bench.where[f]["year"] < year}
        now = {f for f in bench.fires if bench.where[f]["year"] == year}
        forward["P4"].update(split_run(parts, past, now, True)[0])
        for n in OTHERS:
            forward[n].update(saved(f"year{year}_{n}"))
        print("year", year, round(time.time() - began), "s", flush=True)
    result["forward_in_time"] = {"all": {n: report(parts, on(s, keep)) for n, s in forward.items()},
                                 "gain_of_P4_over": {o: B.compare(bench, on(forward["P4"], keep), on(forward[o], keep)) for o in OTHERS}}

    final = parts.fit(bench.fires)
    seconds = []
    for j in np.random.default_rng(0).choice(len(bench.rows), 200, replace=False):
        r = bench.rows[j]
        fire = P.load(r["fire"])
        i = int(r["key"].split("__")[1])
        start = time.perf_counter()
        known = P.state(fire, i)
        cells, far, near = P.candidates(fire, known, r["h"])
        x = P.features(fire, r["h"], cells, far, near, known, P.weather(fire, known["t"]))
        final[0].predict_proba(parts.x[j:j + 1])
        q = final[3].predict_proba(x[:, :P.BASIC])[:, 1]
        shift(q, min(float(np.exp(final[1].predict(parts.x[j:j + 1])[0]) * final[2]), 0.9 * len(q)))
        seconds.append(time.perf_counter() - start)
    result["latency_s"] = {"p50": round(float(np.median(seconds)), 3), "p95": round(float(np.percentile(seconds, 95)), 3)}

    mine, v0 = result["primary"]["P4"], result["primary"]["V0"]
    gain = result["gain_of_P4_over"]
    ahead = result["forward_in_time"]["gain_of_P4_over"]
    result["gates"] = {
        "1 brier gain over V0, range above 0": gain["V0"]["brier_skill_gain_95"][0] > 0,
        "2 iou gain over V0 at least 0": gain["V0"]["iou_gain"] >= 0,
        "3 above every simple baseline, ranges above 0": all(gain[o]["brier_skill_gain_95"][0] > 0 and gain[o]["iou_gain_95"][0] > 0
                                                            for o in PRODUCT),
        "4 area ratio 0.67 to 1.5": 0.67 <= mine["median_area_ratio"] <= 1.5,
        "5 fewer false alarms, not much more missed": mine["false_alarm_share"] <= v0["false_alarm_share"] - 0.10
        and mine["quiet_median_expected_ha"] < v0["quiet_median_expected_ha"] and mine["missed_growth"] <= v0["missed_growth"] + 0.05,
        "6 calibration error no higher than V0": mine["calibration_error"] <= v0["calibration_error"],
        "7 forward in time, both gains above 0": all(g["iou_gain"] > 0 and g["brier_skill_gain"] > 0 for g in ahead.values()),
        "8 p95 latency under 5 s": result["latency_s"]["p95"] < 5}
    result["verdict"] = "GO" if all(result["gates"].values()) else "NO-GO"
    result["wall_s"] = round(time.time() - began)
    (OUT / "results.json").write_text(json.dumps(result, indent=1))
    (OUT / "rows.json").write_text(json.dumps({bench.rows[j]["key"]: {k: round(float(m[k]), 6) if m[k] == m[k] else None
                                                                        for k in ("iou", "brier", "area", "new", "called", "growth", "area_if")}
                                               for j, m in scores["P4"].items()}))
    with open(P.ROOT / "datasets" / "processed" / "p4_model.pkl", "wb") as f:
        pickle.dump({"models": final, "threshold": max(picks["P4"], key=picks["P4"].count)}, f)
    print(json.dumps({k: result[k] for k in ("primary", "gain_of_P4_over", "gates", "verdict", "latency_s", "wall_s")}, indent=1))


if __name__ == "__main__":
    assert sys.argv[1:] == ["run"], __doc__
    main()
