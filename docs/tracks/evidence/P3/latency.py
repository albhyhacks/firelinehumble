"""Time and memory of one forecast with the adopted model, on an idle machine, after `benchmark.py run F`.

PYTHONPATH=. datasets/raw/.venv/bin/python docs/tracks/evidence/P3/latency.py
"""
import json
import os
import resource
import time

import numpy as np

from tools import benchmark as B
from tools import progression as P

result = json.loads((B.OUT / "results_F.json").read_text())
name = result["adopted"]
chosen = [c["setting"] for c in result["choices_by_fold"][name]]
bench = B.Bench("F")
model = bench.fit("trees", max(chosen, key=chosen.count), bench.fires)
load_before = os.getloadavg()[0]
del bench.data

fires = {n: P.load(n) for n in P.names()}
cases = [(n, i, h) for n, f in fires.items() for i, h in P.forecast_cases(f)]
cases = [cases[k] for k in np.random.default_rng(0).choice(len(cases), 200, replace=False)]
largest = max(((n, len(f["times"]) - 1, 12.0) for n, f in fires.items()),
              key=lambda c: int(P.candidates(fires[c[0]], P.state(fires[c[0]], c[1]), 12.0)[0].sum()))
seconds, cells_made = [], []
for n, i, h in cases + [largest]:
    fire = fires[n]
    began = time.perf_counter()
    known = P.state(fire, i)
    if not known["burned"].any():
        continue
    cells, far, near = P.candidates(fire, known, h)
    model(P.features(fire, h, cells, far, near, known, P.weather(fire, known["t"])))
    seconds.append(time.perf_counter() - began)
    cells_made.append(int(cells.sum()))
out = {"model": name, "forecasts": len(seconds), "p50_s": round(float(np.median(seconds)), 3),
       "p95_s": round(float(np.percentile(seconds, 95)), 3), "largest_case_cells": cells_made[-1],
       "largest_case_s": round(seconds[-1], 3), "process_peak_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
       "cores": os.cpu_count(), "load_average_before": round(load_before, 2)}
(B.OUT / "latency.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
