"""Run from the project root with python docs/review/check_scores.py.

Uses the two trusted project artifacts. Does not retrain or write to the project.
"""
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from fireline import ai, ai_region

GROUPS = [
    ["past_1km", "past_3km", "past_8km"],
    ["recent_region", "recent_5km"],
    ["rain_7", "rain_30", "rain_90", "vpd", "vpd_7", "vpd_30", "vpd_90"],
    ["day_of_year", "weekday"],
    ["wind_speed"],
    ["road_m"],
]


def check(module):
    model = joblib.load(module.MODEL)
    with np.load(module.TABLE, allow_pickle=False) as table:
        assert list(table["features"]) == model["features"] == module.FEATURES
        test = np.isin(table["year"], [2024, 2025])
        x = table["x"][test].astype(float)
        found = table["found"][test]
        days = table["day"][test]
    scores = module._chance(model, x)
    high = scores > np.quantile(scores[~found], 0.95)
    print(module.__name__, len(found), "rows,", found.sum(), "detections")
    print("AP", average_precision_score(found, scores), "AUC", roc_auc_score(found, scores))
    print("Above threshold", high.sum(), "including", (found & high).sum(), "detections")
    if module is not ai_region:
        return
    ranks = []
    for i in np.flatnonzero(found):
        background = scores[(days == days[i]) & ~found]
        if len(background):
            ranks.append(np.mean(background < scores[i]))
    print("Same-day AUC", np.mean(ranks), "top group", np.sum(np.array(ranks) >= .95), "of", len(ranks))
    rng = np.random.default_rng(45)
    for names in GROUPS:
        columns = [module.FEATURES.index(name) for name in names]
        shuffled = x.copy()
        values = []
        for _ in range(5):
            shuffled[:, columns] = x[rng.permutation(len(x))][:, columns]
            values.append(average_precision_score(found, module._chance(model, shuffled)))
        print(", ".join(names), "mean AP", round(float(np.mean(values)), 5))


if __name__ == "__main__":
    for module in (ai, ai_region):
        check(module)
