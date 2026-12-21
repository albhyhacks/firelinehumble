"""Real inputs, no truth: does the state built from three sensors foretell the fourth? v3 against v4, CAL01 inputs only.

    PYTHONPATH=. python tools/state_sensors.py
"""
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from tools import fire_state, ps1
from tools.state_eval import CUTS, OUT


def main():
    with zipfile.ZipFile(ps1.PACKAGE) as z:
        land, t = ps1.terrain(z), ps1.thermal(z)
        start = pd.read_csv(z.open("scenario_catalog.csv")).set_index("scenario_id").loc["CAL01", "initial_ignition_cell"]
    t, ignition = t[t["scenario_id"] == "CAL01"], int(start[1:])
    result = {}
    for held in sorted(t["source_id"].unique()):
        hot, got, rest = [], {"v3_burning": [], "v4_burning": [], "v3_affected": [], "v4_affected": []}, t[t["source_id"] != held]
        for k in CUTS:
            test = t[(t["source_id"] == held) & (t["event_step"] > k - 6) & (t["event_step"] <= k)]
            cells = test["cell"].to_numpy()
            hot.append(test["value"].to_numpy() >= ps1.HOT)
            old = ps1.front(rest, "CAL01", k, ignition, land["burnable"])
            new = fire_state.estimate(rest, "CAL01", k, ignition, land["burnable"])
            for key, grid in (("v3_burning", old[0]), ("v4_burning", new["burning"]), ("v3_affected", old[1]), ("v4_affected", new["affected"])):
                got[key].append(grid.ravel()[cells])
        y = np.concatenate(hot)
        result[held] = {key: round(float(roc_auc_score(y, np.concatenate(v))), 3) for key, v in got.items()}
    (Path(OUT) / "sensors.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
