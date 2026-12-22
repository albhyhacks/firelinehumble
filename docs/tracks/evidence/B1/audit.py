"""B1: leakage audit of the Nilgiris fire risk model, on the development years only. 2024-2025 are never loaded.

Run from the repository root: PYTHONPATH=. python docs/tracks/evidence/B1/audit.py

The saved table keeps no cell positions. Each row's weather grid point is recovered from its wind speed and
temperature, and the recovery is proved by rebuilding every same-day weather feature exactly. The same rows then get
the weather of the day before, which was all knowable when the day started.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from fireline import CONFIG
from fireline.ai import air
from fireline.ai_region import C, FEATURES, MAKERS, TABLE, _range, _scores

HERE = Path(__file__).parent
WEATHER = ["temp_c", "humidity", "moisture", "dry_days", "wind_speed", "vpd",
           "rain_7", "rain_30", "rain_90", "vpd_7", "vpd_30", "vpd_90"]
PAST, RECENT = ["past_1km", "past_3km", "past_8km"], ["recent_region", "recent_5km"]
LAST = CONFIG["ai"]["years"]["check"][1]

with np.load(TABLE, allow_pickle=False) as z:
    keep = z["year"] <= LAST
    x, found, year, day = (z[k][keep] for k in ("x", "found", "year", "day"))
    assert list(z["features"]) == FEATURES
col = {f: i for i, f in enumerate(FEATURES)}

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
points = [g.set_index("day") for _, g in w.groupby(["latitude", "longitude"])]


def weather_features(point, days, height):
    d = point.reindex(days)
    temp, humidity, moisture = air(d["temperature_2m_max"].to_numpy(), d["relative_humidity_2m_min"].to_numpy(),
                                   d["grid_height_m"].to_numpy(), height)
    have = {"temp_c": temp, "humidity": humidity, "moisture": moisture, "wind_speed": d["wind_speed_10m_max"].to_numpy(),
            **{k: d[k].to_numpy() for k in ("dry_days", "vpd", "rain_7", "rain_30", "rain_90", "vpd_7", "vpd_30", "vpd_90")}}
    return np.stack([have[f] for f in WEATHER], axis=1).astype(np.float32)


cols = [col[f] for f in WEATHER]
height = x[:, col["height"]].astype(float)
error = np.stack([np.abs(weather_features(p, day, height) - x[:, cols]).max(axis=1) for p in points])
error = np.where(np.isfinite(error), error, np.inf)
best = error.argmin(axis=0)
matched = error.min(axis=0) < 1e-2
lag = np.full((len(x), len(cols)), np.nan, np.float32)
for k, p in enumerate(points):
    m = best == k
    lag[m] = weather_features(p, day[m] - 1, height[m])
usable = matched & np.isfinite(lag).all(axis=1)
recovery = {"rows": int(len(x)), "rebuilt_within_0.01": int(matched.sum()), "with_a_previous_day": int(usable.sum()),
            "worst_rebuild_error_among_matched": float(error.min(axis=0)[matched].max())}
print(recovery, flush=True)
assert matched.mean() > 0.99, "the weather features could not be rebuilt, so the lag test would mean nothing"

x, found, year, day, lag = x[usable], found[usable], year[usable], day[usable], lag[usable]
asof = x.copy()
asof[:, cols] = lag
drop = lambda names: [i for i, f in enumerate(FEATURES) if f not in names]
only = lambda names: [col[f] for f in names]
VARIANTS = {"full": (x, drop([])), "weather_of_the_day_before": (asof, drop([])), "history_only": (x, only(PAST + RECENT)),
            "environment_only": (x, drop(PAST + RECENT)), "no_past_years": (x, drop(PAST))}

folds = range(C["first_fold"], LAST + 1)
p = {n: np.full(len(x), np.nan) for n in [*VARIANTS, "history_shuffled"]}
for y in folds:
    a, b = year < y, year == y
    for name, (table, use) in VARIANTS.items():
        model = MAKERS["forest"]().fit(table[a][:, use], found[a])
        p[name][b] = model.predict_proba(table[b][:, use])[:, 1]
        if name == "full":  # same model, history columns dealt out again among the scored rows
            mixed = table[b].copy()
            order = np.random.default_rng(y).permutation(b.sum())
            for i in only(PAST + RECENT):
                mixed[:, i] = mixed[order, i]
            p["history_shuffled"][b] = model.predict_proba(mixed)[:, 1]
    print("fold", y, "done", flush=True)

out = {"years_scored": [folds[0], LAST], "test_years_loaded": False, "weather_recovery": recovery,
       "rows_scored": int(np.isin(year, folds).sum()), "fires_scored": int(found[np.isin(year, folds)].sum()), "variants": {}}
scored = np.isin(year, folds)
for name, v in p.items():
    each = [_scores(found[year == y], v[year == y], day[year == y]) for y in folds]
    out["variants"][name] = {"mean_over_years": {k: round(float(np.mean([e[k] for e in each])), 4) for k in each[0]},
                             "average_precision_by_year": {int(y): e["average_precision"] for y, e in zip(folds, each)}}
    if name != "full":
        r = _range(found[scored], p["full"][scored], v[scored], day[scored])
        out["variants"][name]["full_minus_this_pooled_ap_95_range"] = r["gain_95_range"]
(HERE / "results.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out["variants"], indent=1))
