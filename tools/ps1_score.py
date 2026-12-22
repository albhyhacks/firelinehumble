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
           "true_cells": int(y.sum()), "base_rate": round(zero, 5), "expected_cells": round(float(p.sum()), 1),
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


def aligned(z, manifest):
    """Scenarios, checkpoints and cell ids agree, checked on the key columns before any truth value is read."""
    keys = ["scenario_id", "cutoff_step", "cell_id"]
    cuts = pd.read_csv(z.open("checkpoints.csv"))
    truth = pd.read_csv(z.open("calibration_truth.csv"), usecols=keys)
    cells = {f"C{i:04d}" for i in range(ps1.N * ps1.N)}
    assert set(truth["scenario_id"]) == {"CAL01"}, "truth holds another scenario"
    want = {(r.scenario_id, r.cutoff_step) for r in cuts.itertuples()}
    for name in manifest["predictions_sha256"]:
        p = pd.read_csv(ps1.MADE / f"predictions_{name}.csv")
        for frame, pairs in ((p, want), (truth, {x for x in want if x[0] == "CAL01"})):
            assert not frame.duplicated(keys).any() and set(zip(frame["scenario_id"], frame["cutoff_step"])) == pairs, name
            assert all(set(g["cell_id"]) == cells for _, g in frame.groupby(keys[:2])), name
        values = p[["burning_now", "affected_now", "new_affected_3", "new_affected_6"]].to_numpy()
        assert np.isfinite(values).all() and values.min() >= 0 and values.max() <= 1, name
    return {"checkpoints": len(want), "cal01_checkpoints": int(truth["cutoff_step"].nunique()), "cells_each": len(cells)}


def main():
    manifest = json.loads((ps1.OUT / "manifest.json").read_text())
    for name, digest in manifest["predictions_sha256"].items():
        assert sha256((ps1.MADE / f"predictions_{name}.csv").read_bytes()).hexdigest() == digest, f"{name} changed after freezing"
    assert not (ps1.OUT / "scores.json").exists(), "already scored once: scores.json is kept"
    assert sha256(ps1.PACKAGE.read_bytes()).hexdigest() == manifest["package_sha256"]
    with zipfile.ZipFile(ps1.PACKAGE) as z:
        checks = aligned(z, manifest)
        print("hashes and alignment verified:", checks)
        truth = pd.read_csv(z.open("calibration_truth.csv")).sort_values(["cutoff_step", "cell_id"])
        land, w, t = ps1.terrain(z), ps1.weather(z), ps1.thermal(z)
        catalog = pd.read_csv(z.open("scenario_catalog.csv")).set_index("scenario_id")
    assert np.isin(truth[["burning_now", "affected_now", "new_affected_3", "new_affected_6"]].to_numpy(), (0, 1)).all()
    assert (truth["burnable"].to_numpy() == np.tile(land["burnable"].ravel(), checks["cal01_checkpoints"])).all(), "burnable differs"
    keep = truth["burnable"].to_numpy() == 1
    result = {"approved": True, "scored": "CAL01", "status": "diagnostic, previously exposed data, not validation",
              "organiser_rules": "none found in the package or repository", "checks": checks, "per_checkpoint": {}, "candidates": {}, "true_present_state": {}}
    for name in manifest["predictions_sha256"]:
        p = pd.read_csv(ps1.MADE / f"predictions_{name}.csv")
        p = p[p["scenario_id"] == "CAL01"].sort_values(["cutoff_step", "cell_id"])
        assert (p[["cutoff_step", "cell_id"]].to_numpy() == truth[["cutoff_step", "cell_id"]].to_numpy()).all()
        for c in ("burning_now", "affected_now", "new_affected_3", "new_affected_6"):
            for k in truth["cutoff_step"].unique():
                at = keep & (truth["cutoff_step"].to_numpy() == k)
                result["per_checkpoint"].setdefault(name, {}).setdefault(c, {})[str(k)] = score(truth[c].to_numpy()[at], p[c].to_numpy()[at])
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
    print(json.dumps({k: result[k] for k in ("candidates", "true_present_state")}, separators=(",", ":")))


if __name__ == "__main__":
    if "--owner-approved" not in sys.argv:
        sys.exit("not scored: needs the owner's approval (--owner-approved)")
    main()
