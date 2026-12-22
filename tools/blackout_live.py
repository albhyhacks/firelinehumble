"""Data for the live Blackout page (/blackout.html): old forecast, new particle filter and, for CAL01, the truth.

    PYTHONPATH=. .venv/bin/python tools/blackout_live.py      # after tools/ps1.py and tools/ps1_spread.py

Writes datasets/processed/ps1v3/blackout_view.json (gitignored: it holds organiser truth for CAL01).
"""
import json
import sys
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools import ps1  # noqa: E402

TARGETS = ["burning_now", "affected_now", "new_affected_3", "new_affected_6"]
OUT = ps1.MADE / "blackout_view.json"


def main():
    old = pd.read_csv(ps1.MADE / "predictions.csv").sort_values(["scenario_id", "cutoff_step", "cell_id"])
    new = pd.read_csv(ps1.MADE / "predictions_filter.csv").sort_values(["scenario_id", "cutoff_step", "cell_id"])
    with zipfile.ZipFile(ps1.PACKAGE) as z:
        truth = pd.read_csv(z.open("calibration_truth.csv")).sort_values(["scenario_id", "cutoff_step", "cell_id"])
        land = ps1.terrain(z)
    view = {"size": ps1.N, "targets": TARGETS, "burnable": land["burnable"].ravel().astype(int).tolist(),
            "elevation": [round(float(v)) for v in land["elevation"].ravel()], "frames": []}
    for (sc, k), g in new.groupby(["scenario_id", "cutoff_step"]):
        o = old[(old.scenario_id == sc) & (old.cutoff_step == k)]
        frame = {"scenario": sc, "step": int(k), "old": {}, "new": {}, "truth": None}
        for c in TARGETS:
            frame["old"][c] = [round(float(v), 3) for v in o[c]]
            frame["new"][c] = [round(float(v), 3) for v in g[c]]
        t = truth[(truth.scenario_id == sc) & (truth.cutoff_step == k)]
        if len(t):
            frame["truth"] = {c: t[c].astype(int).tolist() for c in TARGETS}
        view["frames"].append(frame)
    # Unseen test fires (tools/make_test_fire.py), when both models have been run on them: same map, answers kept apart.
    for truth_file in sorted((ps1.MADE.parent / "test_fires").glob("test_fire_*_truth.csv")):
        stem = truth_file.name[: -len("_truth.csv")]
        old_file, new_file = truth_file.with_name(stem + "_current.csv"), truth_file.with_name(stem + "_filter.csv")
        if not (old_file.exists() and new_file.exists()):
            continue
        t = pd.read_csv(truth_file).sort_values(["cutoff_step", "cell_id"])
        o, g = (pd.read_csv(f).sort_values(["cutoff_step", "cell_id"]) for f in (old_file, new_file))
        name = "UNSEEN " + stem.split("_")[-1]
        for k in sorted(t.cutoff_step.unique()):
            pick = lambda d: d[d.cutoff_step == k]          # noqa: E731
            view["frames"].append({"scenario": name, "step": int(k),
                                   "old": {c: [round(float(v), 3) for v in pick(o)[c]] for c in TARGETS},
                                   "new": {c: [round(float(v), 3) for v in pick(g)[c]] for c in TARGETS},
                                   "truth": {c: pick(t)[c].astype(int).tolist() for c in TARGETS}})
    OUT.write_text(json.dumps(view, separators=(",", ":")))
    print(OUT.relative_to(ROOT), round(OUT.stat().st_size / 1e6, 1), "MB,", len(view["frames"]), "frames")


if __name__ == "__main__":
    main()
