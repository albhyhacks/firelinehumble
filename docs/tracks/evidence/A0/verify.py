"""A0: every SHA-256 of the M0 manifest against the files, and the two saved score arrays recomputed.

PYTHONPATH=. python docs/tracks/evidence/A0/verify.py
Recomputing the scores reads 2024-2025 once. Nothing is fitted, chosen or printed about them beyond match or not.
"""
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np

from fireline import ai, ai_region

m = json.loads(Path("docs/intelligence_m0/baseline_manifest.json").read_text())
digest = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
found = {digest(p): str(p) for p in Path(".").rglob("*") if p.is_file() and ".git" not in p.parts}
for name, module in (("general", ai), ("ooty", ai_region)):
    with np.load(module.TABLE, allow_pickle=False) as z:
        x = z["x"][np.isin(z["year"], [2024, 2025])].astype(float)
    found[hashlib.sha256(module._chance(joblib.load(module.MODEL), x).tobytes()).hexdigest()] = f"recomputed {name} scores"


def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            walk(v, f"{path}/{k}")
    elif isinstance(o, str) and len(o) == 64:
        print("match " if o in found else "DIFFER", path, found.get(o, ""))


walk(m)

# The Ooty forest adds its trees on several threads, so the last bits of a sum may differ from run to run.
from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402

with np.load(ai_region.TABLE, allow_pickle=False) as z:
    keep = np.isin(z["year"], [2024, 2025])
    x, y = z["x"][keep].astype(float), z["found"][keep]
saved = m["models"]["ooty"]
model = joblib.load(ai_region.MODEL)
runs = [ai_region._chance(model, x) for _ in range(5)]
model["trees"].n_jobs = 1
one = ai_region._chance(model, x)
print(f"ooty AP {average_precision_score(y, one):.10f} saved {saved['ap']:.10f}")
print(f"ooty AUC {roc_auc_score(y, one):.10f} saved {saved['roc_auc']:.10f}")
print("distinct score hashes in 5 threaded runs:", len({r.tobytes() for r in runs}),
      "| largest difference from one thread:", float(max(np.abs(r - one).max() for r in runs)))
print("one-thread hash equals the saved one:", hashlib.sha256(one.tobytes()).hexdigest() == saved["score_sha256"])
