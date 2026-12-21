"""P5: the Nilgiris ignition model with only knowable-time weather (docs/tracks/PROTOCOL_P5.md).

    PYTHONPATH=. python tools/p5.py      from the repository root, app environment, needs pandas; offline
"""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from fireline import CONFIG
from fireline.ai import air
from fireline.ai_region import C, FEATURES, MAKERS, ROOT, TABLE, YEARS, _calibrate, _logit, _range, _scores

OUT = ROOT / "docs" / "tracks" / "evidence" / "P5"
MODEL = ROOT / "data" / "ignition_region_asof.joblib"
WEATHER = ["temp_c", "humidity", "moisture", "dry_days", "wind_speed", "vpd",
           "rain_7", "rain_30", "rain_90", "vpd_7", "vpd_30", "vpd_90"]
COL = {f: i for i, f in enumerate(FEATURES)}


def daily():
    """One table of daily weather per grid point, indexed by day, with the running sums the model uses."""
    w = pd.read_csv(TABLE.parent / "weather_daily.csv", parse_dates=["date"]).sort_values(["latitude", "longitude", "date"])
    w["day"] = (w["date"] - pd.Timestamp("1970-01-01")).dt.days
    new_season = w.groupby(["latitude", "longitude"])["day"].diff() != 1
    w["dry_days"] = w.groupby((new_season | (w["precipitation_sum"] >= CONFIG["ai"]["rain_mm"])).cumsum()).cumcount()
    t = w["temperature_2m_max"]
    w["vpd"] = 0.6108 * np.exp(17.27 * t / (t + 237.3)) * (1 - w["relative_humidity_2m_min"] / 100)
    season = w.groupby(new_season.cumsum())
    for n in (7, 30, 90):
        w[f"rain_{n}"] = season["precipitation_sum"].transform(lambda s: s.rolling(n, min_periods=1).sum())
        w[f"vpd_{n}"] = season["vpd"].transform(lambda s: s.rolling(n, min_periods=1).mean())
    return [g.set_index("day") for _, g in w.groupby(["latitude", "longitude"])]


def weather_features(point, days, height):
    d = point.reindex(days)
    temp, humidity, moisture = air(d["temperature_2m_max"].to_numpy(), d["relative_humidity_2m_min"].to_numpy(),
                                   d["grid_height_m"].to_numpy(), height)
    have = {"temp_c": temp, "humidity": humidity, "moisture": moisture, "wind_speed": d["wind_speed_10m_max"].to_numpy(),
            **{k: d[k].to_numpy() for k in ("dry_days", "vpd", "rain_7", "rain_30", "rain_90", "vpd_7", "vpd_30", "vpd_90")}}
    return np.stack([have[f] for f in WEATHER], axis=1).astype(np.float32)


def day_before(x, day, points):
    """x with each row's weather replaced by the day before's, and which rows could be rebuilt exactly."""
    cols = [COL[f] for f in WEATHER]
    height = x[:, COL["height"]].astype(float)
    error = np.stack([np.abs(weather_features(p, day, height) - x[:, cols]).max(axis=1) for p in points])
    error = np.where(np.isfinite(error), error, np.inf)
    best, matched = error.argmin(axis=0), error.min(axis=0) < 1e-2
    lag = np.full((len(x), len(cols)), np.nan, np.float32)
    for k, p in enumerate(points):
        m = best == k
        lag[m] = weather_features(p, day[m] - 1, height[m])
    out = x.copy()
    out[:, cols] = lag
    return out, matched & np.isfinite(lag).all(axis=1)


def logistic():
    return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000))


MEMBERS = {"forest": MAKERS["forest"], "boosted": MAKERS["boosted"], "logistic": logistic}
CANDIDATES = {"A0": ["forest"], "K1": ["boosted"], "K2": ["forest", "boosted"], "K3": ["forest", "boosted", "logistic"]}


class Mean:
    """Mean chance of several fitted models, with predict_proba like each of them."""

    def __init__(self, x, found, names):
        self.parts = [MEMBERS[n]().fit(x, found) for n in names]

    def predict_proba(self, x):
        return np.mean([m.predict_proba(x) for m in self.parts], axis=0)


def calibration(found, raw, year, stands_for):
    rows = []
    for y in range(2020, YEARS["check"][1] + 1):
        a, b = (year >= C["first_fold"]) & (year < y), year == y
        line = _calibrate(raw[a], found[a], stands_for[a])
        z = line[0] + line[1] * _logit(raw[b])[:, 0]
        sample = 1 / (1 + np.exp(-(z + np.log(stands_for[b]))))
        real, w, f = 1 / (1 + np.exp(-z)), stands_for[b], found[b]
        rows.append({"year": y, "predicted_over_detected": float(np.sum(w * real) / np.sum(w * f)),
                     "log_loss": float(-np.mean(np.where(f, np.log(sample), np.log1p(-sample)))),
                     "brier": float(np.mean((sample - f) ** 2))})
    return {"by_year": rows, **{k: round(float(np.mean([r[k] for r in rows])), 5) for k in ("predicted_over_detected", "log_loss", "brier")}}


def main():
    with np.load(TABLE, allow_pickle=False) as z:
        assert list(z["features"]) == FEATURES
        x, found, year, day, stands_for = (z[k] for k in ("x", "found", "year", "day", "stands_for"))
    asof, usable = day_before(x, day, daily())
    print(f"{usable.sum()} of {len(x)} rows rebuilt", flush=True)
    assert usable.mean() > 0.99
    x, asof, found, year, day, stands_for = (v[usable] for v in (x, asof, found, year, day, stands_for))
    folds = range(C["first_fold"], YEARS["check"][1] + 1)
    nogreen = [i for i, f in enumerate(FEATURES) if f != "greenness"]
    p = {n: np.full(len(x), np.nan) for n in ["leaky", *CANDIDATES, "A0_without_greenness"]}
    for y in folds:
        a, b = year < y, year == y
        fitted = {n: MEMBERS[n]().fit(asof[a], found[a]) for n in MEMBERS}
        for name, members in CANDIDATES.items():
            p[name][b] = np.mean([fitted[m].predict_proba(asof[b])[:, 1] for m in members], axis=0)
        p["leaky"][b] = MAKERS["forest"]().fit(x[a], found[a]).predict_proba(x[b])[:, 1]
        p["A0_without_greenness"][b] = MAKERS["forest"]().fit(asof[a][:, nogreen], found[a]).predict_proba(asof[b][:, nogreen])[:, 1]
        print("fold", y, "done", flush=True)
    scored = np.isin(year, folds)
    result = {"rows": int(usable.sum()), "development": {}}
    for name, v in p.items():
        each = [_scores(found[year == y], v[year == y], day[year == y]) for y in folds]
        result["development"][name] = {"mean": {k: round(float(np.mean([e[k] for e in each])), 4) for k in each[0]},
                                       "average_precision_by_year": [e["average_precision"] for e in each]}
    base = result["development"]["A0"]
    passed = []
    for name in ["K1", "K2", "K3"]:
        r = result["development"][name]
        gain = _range(found[scored], p[name][scored], p["A0"][scored], day[scored])["gain_95_range"]
        wins = int(np.sum(np.array(r["average_precision_by_year"]) > np.array(base["average_precision_by_year"])))
        r["against_A0"] = {"ap_gain_95": gain, "years_better": wins,
                           "passes": bool(gain[0] > 0 and wins >= 5 and r["mean"]["same_day_auc"] >= base["mean"]["same_day_auc"])}
        if r["against_A0"]["passes"]:
            passed.append(name)
    chosen = max(passed, key=lambda n: result["development"][n]["mean"]["average_precision"]) if passed else "A0"
    result["chosen"] = chosen
    result["leaky_minus_chosen_ap_95"] = _range(found[scored], p["leaky"][scored], p[chosen][scored], day[scored])["gain_95_range"]
    result["calibration"] = {n: calibration(found, p[n], year, stands_for) for n in ("leaky", chosen)}

    # 2024-2025, once, after the choice
    learn, t = year <= YEARS["check"][1], (year >= YEARS["test"][0]) & (year <= YEARS["test"][1])
    result["second_look_2024_2025"] = {"rows": int(t.sum()), "detections": int(found[t].sum())}
    probs = {}
    for label, table, members in (("leaky", x, ["forest"]), (chosen, asof, CANDIDATES[chosen])):
        model = Mean(table[learn], found[learn], members)
        line = _calibrate(p[label][scored], found[scored], stands_for[scored])
        probs[label] = model.predict_proba(table[t])[:, 1]
        real = 1 / (1 + np.exp(-(line[0] + line[1] * _logit(probs[label])[:, 0])))
        result["second_look_2024_2025"][label] = {**_scores(found[t], probs[label], day[t]),
            "predicted_over_detected": round(float(np.sum(stands_for[t] * real) / np.sum(stands_for[t] * found[t])), 3)}
        if label != "leaky":
            joblib.dump({"trees": model if len(members) > 1 else model.parts[0], "features": FEATURES, "line": line}, MODEL, compress=3)
    result["second_look_2024_2025"]["leaky_minus_chosen_ap_95"] = _range(found[t], probs["leaky"], probs[chosen], day[t])["gain_95_range"]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    from tools.p5 import main as run  # so the saved model names its classes by module, not __main__
    run()
