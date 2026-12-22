"""60-minute results on the Portuguese development fires, from P3 and P4's saved per-case scores. No model is fitted.

    PYTHONPATH=. datasets/raw/.venv/bin/python tools/horizon1.py
"""
import json

import numpy as np

from tools import benchmark as B
from tools import forecaster as F
from tools import progression as P

OUT = P.ROOT / "docs" / "tracks" / "evidence" / "H1"


def table(bench, scores):
    cases = {j: m for j, m in scores.items() if bench.rows[j]["h"] == 1}
    s = B.summary(bench, cases, detail=False)
    tp = np.array([m["iou"] * (m["called"] + m["new"]) / (1 + m["iou"]) if m["new"] else 0.0 for m in cases.values()])
    called, new = np.array([m["called"] for m in cases.values()]), np.array([m["new"] for m in cases.values()])
    quiet = new == 0
    s.update(precision=round(float(tp.sum() / max(called.sum(), 1)), 3), recall=round(float(tp.sum() / max(new.sum(), 1)), 3),
             missed_growth_cases=round(float(np.mean(called[~quiet] == 0)), 3), quiet_cases_with_a_call=round(float(np.mean(called[quiet] > 0)), 3))
    return s


def main():
    bench = B.Bench("F")
    models = {n: F.saved(n)[0] for n in ("disc", "wind_ellipse", "persistence", "engine_frozen", "V0")}
    result = {"horizon_h": 1, "cases": sum(r["h"] == 1 for r in bench.rows), "models": {n: table(bench, s) for n, s in models.items()}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
