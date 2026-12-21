"""P9 of docs/tracks/PROTOCOL_P9.md: the ignition model without post-dated layers, and inputs that serve it.

    PYTHONPATH=. python tools/p9.py      app environment, offline
"""
import json
from hashlib import sha256

import joblib
import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix

from fireline import CONFIG
from fireline.ai_region import BASIC, C, FEATURES, INPUTS, MAKERS, MODEL, ROOT, TABLE, YEARS, _calibrate, _range, _scores
from tools.p5 import COL, WEATHER, daily, day_before

OUT = ROOT / "docs" / "tracks" / "evidence" / "P9"
SERVED, SERVED_INPUTS = ROOT / "data" / "ignition_research.joblib", ROOT / "data" / "ooty_fire_asof.npz"
LATER = ["greenness", "density", "road_m", "built_2km", "crop_1km", "tree_1km", *(f["name"] for k, f in CONFIG["fuels"].items() if k)]
HISTORY = ["past_1km", "past_3km", "past_8km", "recent_region", "recent_5km"]
MAP_DAY = "2024-03-31"


def grouping():
    """How many detections were the first of their fire when seen, but not once later detections joined groups."""
    f = pd.read_csv(TABLE.parent / "detections.csv", dtype={"acq_time": str})
    f = f[(f["type"] == 0) & f["confidence"].isin(["n", "h"])]
    when = pd.to_datetime(f["acq_date"] + " " + f["acq_time"].str.zfill(4), format="%Y-%m-%d %H%M") + pd.Timedelta(hours=5.5)
    t = ((when - pd.Timestamp("1970-01-01")) / pd.Timedelta(days=1)).to_numpy()
    lat, lon = f["latitude"].to_numpy(), f["longitude"].to_numpy()
    xy = np.c_[lon * 111.32 * np.cos(np.radians(lat.mean())), lat * 110.57]     # km, flat over 90 km
    order = np.argsort(t)
    t, xy = t[order], xy[order]
    same = C["same_fire"] if "same_fire" in C else CONFIG["ai"]["same_fire"]
    z = np.c_[xy / same["km"], t / same["days"]]
    pairs = cKDTree(z).query_pairs(1.0, p=np.inf, output_type="ndarray")
    n = len(t)
    graph = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), (n, n))
    label = connected_components(graph, directed=False)[1]
    first_in_the_end = np.zeros(n, bool)
    first_in_the_end[np.unique(label, return_index=True)[1]] = True
    earlier = np.zeros(n, bool)
    earlier[pairs.max(axis=1)] = True       # linked to a detection before it, so never first
    first_when_seen = ~earlier
    return {"detections": n, "first_when_seen": int(first_when_seen.sum()), "first_after_grouping_all": int(first_in_the_end.sum()),
            "differ": int((first_when_seen != first_in_the_end).sum())}


def main():
    with np.load(TABLE, allow_pickle=False) as z:
        assert list(z["features"]) == FEATURES
        x, found, year, day, stands_for = (z[k] for k in ("x", "found", "year", "day", "stands_for"))
    points = daily()
    asof, usable = day_before(x, day, points)
    keep = usable & (year <= YEARS["check"][1])
    asof, found, year, day, stands_for = (v[keep] for v in (asof, found, year, day, stands_for))
    columns = {"A0": list(range(len(FEATURES))), "A1": [i for i, f in enumerate(FEATURES) if f not in LATER],
               "history_only": [COL[f] for f in HISTORY], "old_simple": [COL[f] for f in BASIC]}
    folds = range(C["first_fold"], YEARS["check"][1] + 1)
    p = {n: np.full(len(asof), np.nan) for n in columns}
    for y in folds:
        a, b = year < y, year == y
        for name, use in columns.items():
            maker = MAKERS["simple" if name == "old_simple" else "forest"]
            p[name][b] = maker().fit(asof[a][:, use], found[a]).predict_proba(asof[b][:, use])[:, 1]
        print("fold", y, flush=True)
    scored, late = np.isin(year, folds), year >= 2022
    result = {"grouping": grouping(), "removed_from_A1": [f for f in FEATURES if f in LATER], "development": {}}
    for name, v in p.items():
        each = {y: _scores(found[year == y], v[year == y], day[year == y]) for y in folds}
        over = lambda ys: {k: round(float(np.mean([each[y][k] for y in ys])), 4) for k in each[ys[0]]}
        result["development"][name] = {"2017_2023": over(list(folds)), "2022_2023": over([2022, 2023])}
    gains = {o: _range(found[scored], p["A1"][scored], p[o][scored], day[scored])["gain_95_range"] for o in ("history_only", "old_simple", "A0")}
    result["A1_ap_gain_95_over"] = gains
    a0, a1 = (result["development"][n] for n in ("A0", "A1"))
    qualified = gains["history_only"][0] > 0 and gains["old_simple"][0] > 0
    close = all(a1[k]["average_precision"] >= a0[k]["average_precision"] - 0.01 for k in ("2017_2023", "2022_2023"))
    chosen = "A1" if qualified and close else "A0"
    result.update(A1_qualified=bool(qualified), A1_within_0_01_of_A0=bool(close), served=chosen)

    use = columns[chosen]
    model = MAKERS["forest"]().fit(asof[:, use], found)
    joblib.dump({"trees": model, "features": [FEATURES[i] for i in use], "line": _calibrate(p[chosen][scored], found[scored], stands_for[scored]),
                 "weather": "day before", "trained_to": YEARS["check"][1]}, SERVED, compress=3)

    # Serving inputs: the Ooty map with the weather of the day before its own day.
    with np.load(INPUTS, allow_pickle=False) as z:
        ox, elevation = z["x"], z["elevation"]
    today = int(pd.Timestamp(MAP_DAY).timestamp() // 86400)
    before, rebuilt = day_before(ox, np.full(len(ox), today), points)
    weather = [COL[f] for f in WEATHER]
    old = joblib.load(MODEL)
    checks = {"feature_names_match_shipped_model": old["features"] == FEATURES,
              "cells_whose_weather_rebuilds": int(rebuilt.sum()), "cells": len(ox),
              "non_weather_columns_unchanged": bool(np.array_equal(np.delete(before, weather, 1), np.delete(ox, weather, 1))),
              "median_change_to_day_before": {f: round(float(np.median(before[:, COL[f]] - ox[:, COL[f]])), 3) for f in ("temp_c", "humidity", "wind_speed", "dry_days")}}
    assert rebuilt.all() and checks["non_weather_columns_unchanged"] and checks["feature_names_match_shipped_model"]
    np.savez_compressed(SERVED_INPUTS, x=before.astype(np.float32), elevation=elevation, features=np.array(FEATURES),
                        weather_date=str(np.datetime64(today - 1, "D")), valid_date=MAP_DAY)
    result["serving"] = checks
    result["sha256"] = {f.name: sha256(f.read_bytes()).hexdigest() for f in (SERVED, SERVED_INPUTS, MODEL, INPUTS)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
