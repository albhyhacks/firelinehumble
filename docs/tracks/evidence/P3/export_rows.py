"""Keep the per-case scores of the models beside the results; the cache they come from is not in git."""
import json
import pickle
from pathlib import Path

for which in "GF":
    cache = Path("datasets/processed/bench") / which
    keys = [r["key"] for r in json.loads((cache / "index.json").read_text())]
    out = {}
    for name in ("disc", "wind_ellipse", "persistence", "engine_frozen", "V0", "V1", "V3"):
        scores = pickle.loads(next(cache.glob("step_" + "?" * 12 + f"_{name}.pkl")).read_bytes())[0]
        assert len(scores) == len(keys)
        out[name] = {keys[j]: [round(float(m[k]), 6) if m[k] == m[k] else None for k in ("iou", "brier", "brier0", "area", "new", "called")]
                     for j, m in scores.items()}
    Path(f"docs/tracks/evidence/P3/rows_{which}.json").write_text(
        json.dumps({"columns": ["iou", "brier", "brier0", "expected_ha", "new_ha", "cells_called"], "models": out}))
