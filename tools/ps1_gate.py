"""The truth-free gate of PROTOCOL_PS1V2.md addendum 2: does the state built from three sensors foretell the fourth?

    PYTHONPATH=. python tools/ps1_gate.py      CAL01 inputs only
"""
import json
import zipfile

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from tools import ps1


def main():
    with zipfile.ZipFile(ps1.PACKAGE) as z:
        land, t = ps1.terrain(z), ps1.thermal(z)
        cuts = pd.read_csv(z.open("checkpoints.csv"))
        start = pd.read_csv(z.open("scenario_catalog.csv")).set_index("scenario_id").loc["CAL01", "initial_ignition_cell"]
    t = t[t["scenario_id"] == "CAL01"]
    result = {}
    for held in sorted(t["source_id"].unique()):
        hot, scores = [], {"fuse": [[], []], "front": [[], []]}
        for k in cuts[cuts["scenario_id"] == "CAL01"]["cutoff_step"]:
            test = t[(t["source_id"] == held) & (t["event_step"] > k - 6) & (t["event_step"] <= k)]
            cells = test["cell"].to_numpy()
            hot.append(test["value"].to_numpy() >= ps1.HOT)
            for name, estimate in (("fuse", ps1.fuse), ("front", ps1.front)):
                made = estimate(t[t["source_id"] != held], "CAL01", k, int(start[1:]), land["burnable"])
                for i in (0, 1):
                    scores[name][i].append(made[i].ravel()[cells])
        y = np.concatenate(hot)
        result[held] = {"readings": len(y), **{f"{name}_{what}_auc": round(float(roc_auc_score(y, np.concatenate(scores[name][i]))), 3)
                                               for name in scores for i, what in enumerate(("burning", "affected"))}}
    passes = all(r["front_burning_auc"] > r["fuse_burning_auc"] for r in result.values())
    out = ps1.OUT.parent / "PS1v3"
    out.mkdir(parents=True, exist_ok=True)
    (out / "gate.json").write_text(json.dumps({"passes": passes, "held_out": result}, indent=1))
    print(json.dumps({"passes": passes, "held_out": result}, indent=1))


if __name__ == "__main__":
    main()
