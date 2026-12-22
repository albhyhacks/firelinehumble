"""V0 without the inputs the organiser package lacks (docs/tracks/PROTOCOL_PS1V2.md). Portuguese development fires only.

    PYTHONPATH=. datasets/raw/.venv/bin/python tools/v0lite.py
"""
import json
import pickle
from hashlib import sha256

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from tools import benchmark as B
from tools import forecaster as F
from tools import progression as P

OUT = P.ROOT / "docs" / "tracks" / "evidence" / "V0lite"
MODEL = P.ROOT / "data" / "research" / "v0lite.pkl"
MISSING = ["gust", "days_since_rain", "rain_30d", "hour_sin", "hour_cos"]
KEEP = [i for i, n in enumerate(P.FEATURES[:P.BASIC]) if n not in MISSING]


class Lite(B.Bench):
    """The same bench; its trees see only KEEP."""

    def fit(self, kind, setting, fires):
        if kind != "trees":
            return super().fit(kind, setting, fires)
        key = ("lite", json.dumps(setting), frozenset(fires))
        if key not in self.memo:
            x, y, w = (np.concatenate([self.data[j]["train"][k] for j in self.cases(fires)]) for k in range(3))
            given = {k: v for k, v in setting.items() if k != "columns"}
            model = HistGradientBoostingClassifier(**given, learning_rate=0.05, min_samples_leaf=200, l2_regularization=5.0,
                                                   early_stopping=False, random_state=0,
                                                   categorical_features=[KEEP.index(B.COLUMN["fuel"])])
            model.fit(x[:, KEEP].astype(np.float32), y, sample_weight=w * len(w) / w.sum())
            made = lambda x: model.predict_proba(x[:, KEEP].astype(np.float32))[:, 1]
            made.model = model
            self.memo[key] = made
        return self.memo[key]


def main():
    bench = Lite("F")
    scores, picks = {}, []
    for f in range(B.FOLDS):
        out, choice = B.split_run(bench, "V0", bench.fires, {n for n in bench.fires if bench.fold[n] == f})
        scores.update(out)
        picks.append(choice)
        print("fold", f, choice, flush=True)
    others = {n: F.saved(n)[0] for n in ("disc", "V0")}
    at = lambda s, h: {j: m for j, m in s.items() if h is None or bench.rows[j]["h"] == h}
    result = {"columns": [P.FEATURES[i] for i in KEEP], "removed": MISSING}
    for label, h in (("60_minutes", 1), ("all_horizons", None)):
        result[label] = {n: B.summary(bench, at(s, h), detail=False) for n, s in {**others, "V0lite": scores}.items()}
        result[label]["gain_of_V0lite_over"] = {n: B.compare(bench, at(scores, h), at(s, h)) for n, s in others.items()}
    gain = result["60_minutes"]["gain_of_V0lite_over"]["disc"]
    result["passes"] = bool(gain["brier_skill_gain_95"][0] > 0 and gain["iou_gain"] >= 0)

    setting = max((c["setting"] for c in picks), key=[c["setting"] for c in picks].count)
    model = bench.fit("trees", setting, bench.fires).model
    blob = pickle.dumps({"model": model, "keep": KEEP})
    MODEL.write_bytes(blob)
    result["model_sha256"] = sha256(blob).hexdigest()
    MODEL.with_suffix(".sha256").write_text(result["model_sha256"] + "\n")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
