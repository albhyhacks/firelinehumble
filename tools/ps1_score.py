"""Score the frozen organiser predictions on CAL01. Only with the owner's approval (docs/tracks/PROTOCOL_PS1V2.md).

    PYTHONPATH=. python tools/ps1_score.py --owner-approved
"""
import json
import sys
import zipfile
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from tools import ps1


def score(y, p):
    y, p = np.asarray(y, bool), np.asarray(p, float)
    brier, zero = float(np.mean((p - y) ** 2)), float(y.mean())
    out = {"brier": round(brier, 5), "brier_skill_over_nothing": round(1 - brier / zero, 3) if zero else None,
           "average_precision": round(float(average_precision_score(y, p)), 3) if y.any() else None,
           "true_cells": int(y.sum()), "expected_cells": round(float(p.sum()), 1),
           "area_error": round(float((p.sum() - y.sum()) / max(y.sum(), 1)), 3)}
    bins = np.digitize(p, [.01, .03, .1, .2, .35, .5, .7])
    out["calibration_error"] = round(float(sum(abs(p[bins == b].sum() - y[bins == b].sum()) for b in range(8)) / len(y)), 5)
    for t in (0.5, 0.2):
        said = p >= t
        both = int((said & y).sum())
        out[f"at_{t}"] = {"iou": round(both / max(int((said | y).sum()), 1), 3), "precision": round(both / max(int(said.sum()), 1), 3),
                          "recall": round(both / max(int(y.sum()), 1), 3), "false_alarms": int((said & ~y).sum()),
                          "missed": int((~said & y).sum())}
    return out


def main():
    manifest = json.loads((ps1.OUT / "manifest.json").read_text())
    for name, digest in manifest["predictions_sha256"].items():
        assert sha256((ps1.MADE / f"predictions_{name}.csv").read_bytes()).hexdigest() == digest, f"{name} changed after freezing"
    with zipfile.ZipFile(ps1.PACKAGE) as z:
        assert sha256(ps1.PACKAGE.read_bytes()).hexdigest() == manifest["package_sha256"]
        truth = pd.read_csv(z.open("calibration_truth.csv")).sort_values(["cutoff_step", "cell_id"])
        land, w, t = ps1.terrain(z), ps1.weather(z), ps1.thermal(z)
        catalog = pd.read_csv(z.open("scenario_catalog.csv")).set_index("scenario_id")
    keep = truth["burnable"].to_numpy() == 1
    result = {"approved": True, "scored": "CAL01", "candidates": {}, "true_present_state": {}}
    for name in manifest["predictions_sha256"]:
        p = pd.read_csv(ps1.MADE / f"predictions_{name}.csv")
        p = p[p["scenario_id"] == "CAL01"].sort_values(["cutoff_step", "cell_id"])
        assert (p["cell_id"].to_numpy() == truth["cell_id"].to_numpy()).all()
        result["candidates"][name] = {c: score(truth[c].to_numpy()[keep], p[c].to_numpy()[keep])
                                      for c in ("burning_now", "affected_now", "new_affected_3", "new_affected_6")}
    # The same spreading from the true present state: what is left is the spread model's own error. Diagnostic only.
    model = ps1.distance_model()
    lite, ignition = ps1.lite_model(), int(catalog.loc["CAL01", "initial_ignition_cell"][1:])
    made = {"distance": [], "engine": [], "trees_lite": []}
    for k, g in truth.groupby("cutoff_step"):
        b, a = (g[c].to_numpy().reshape(ps1.N, ps1.N).astype(float) for c in ("burning_now", "affected_now"))
        made["distance"].append(ps1.by_distance(model, b, a, land))
        wx = ps1.weather_at(w, "CAL01", k)
        made["engine"].append(ps1.by_engine(b, a, land, wx))
        earlier = truth[truth["cutoff_step"] < k]["cutoff_step"]
        before = (truth[truth["cutoff_step"] == earlier.max()]["affected_now"].to_numpy().reshape(ps1.N, ps1.N).astype(float)
                  if len(earlier) else ps1.estimator()(t, "CAL01", k - 6, ignition, land["burnable"])[1])
        made["trees_lite"].append(ps1.by_trees(lite, before, a, land, wx, k))
    for name, parts in made.items():
        result["true_present_state"][name] = {f"new_affected_{h}": score(truth[f"new_affected_{h}"].to_numpy()[keep],
                                              np.concatenate([x[i].ravel() for x in parts])[keep]) for i, h in ((0, 3), (1, 6))}
    (ps1.OUT / "scores.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    if "--owner-approved" not in sys.argv:
        sys.exit("not scored: needs the owner's approval (--owner-approved)")
    main()
