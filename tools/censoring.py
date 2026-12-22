"""Audit of censored evaluation cases: those whose forecast window ends after the last mapped time of the fire.

    PYTHONPATH=. datasets/raw/.venv/bin/python tools/censoring.py

A case is OBSERVED when issue time + horizon is not after the fire's last map; otherwise the later growth is unobserved
and a 'no growth' label is an assumption (CENSORED). Nothing is fitted. Reads saved scores of P3 and P4 only.
"""
import json

import numpy as np

from tools import benchmark as B
from tools import forecaster as F
from tools import progression as P

OUT = P.ROOT / "docs" / "v5" / "evidence" / "CENSOR" / "censoring.json"


def main():
    bench = B.Bench("F")
    last = {f: P.load(f)["times"][-1] for f in bench.fires}
    first_times = {f: P.load(f)["times"] for f in bench.fires}
    status = {}
    for j, r in enumerate(bench.rows):
        i = int(r["key"].split("__")[1])
        until = first_times[r["fire"]][i] + 60 * r["h"]
        status[j] = "observed" if until <= last[r["fire"]] else "censored"
    models = {n: F.saved(n)[0] for n in ("disc", "wind_ellipse", "persistence", "engine_frozen", "V0")}
    out = {"cases_by_horizon_h": {}, "models": {}}
    for h in (1.0, 3.0, 6.0, 12.0):
        rows = [j for j, r in enumerate(bench.rows) if r["h"] == h]
        grew = lambda j: models["V0"][j]["new"] > 0
        out["cases_by_horizon_h"][str(h)] = {
            "all": len(rows), "observed": sum(status[j] == "observed" for j in rows),
            "censored": sum(status[j] == "censored" for j in rows),
            "censored_with_growth_seen": sum(status[j] == "censored" and grew(j) for j in rows),
            "observed_with_growth": sum(status[j] == "observed" and grew(j) for j in rows),
            "observed_fires": len({bench.rows[j]["fire"] for j in rows if status[j] == "observed"}),
            "observed_growth_fires": len({bench.rows[j]["fire"] for j in rows if status[j] == "observed" and grew(j)})}
    for name, scores in models.items():
        out["models"][name] = {}
        for h in (1.0, 3.0):
            for label, keep in (("all", lambda j: True), ("observed_only", lambda j: status[j] == "observed")):
                subset = {j: m for j, m in scores.items() if bench.rows[j]["h"] == h and keep(j)}
                s = B.summary(bench, subset, detail=False) if subset else {"cases": 0}
                out["models"][name][f"{int(h)}h_{label}"] = {k: s.get(k) for k in ("fires", "cases", "growth_cases", "iou", "brier_skill", "average_precision")}
    OUT.write_text(json.dumps(out, indent=1))
    print(json.dumps(out["cases_by_horizon_h"], indent=1))
    for name, v in out["models"].items():
        print(name, "1h all", v["1h_all"], "| 1h observed", v["1h_observed_only"])


if __name__ == "__main__":
    main()
