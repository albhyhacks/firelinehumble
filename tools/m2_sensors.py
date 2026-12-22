"""Real inputs, no truth: does the state built without one sensor foretell that sensor's readings? v3, v4 and v5.

    PYTHONPATH=. python tools/m2_sensors.py      CAL01 packets only; never reads calibration_truth.csv
"""
import json
import os
import zipfile

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(name, "1")
import numpy as np
import pandas as pd
from multiprocessing import Pool
from sklearn.metrics import roc_auc_score

from tools import arrival, fire_state, m2_eval, ps1

CUTS = (18, 30, 42, 54, 66)


def wind_series(w, scenario, k):
    """Wind towards (u, v) for steps 0..k from the packets that had arrived by k; gaps filled from the previous step."""
    known = w[(w["scenario_id"] == scenario) & (w["available_step"] <= k)].dropna(subset=["u", "v"])
    by = known.groupby("event_step")[["u", "v"]].median().reindex(range(k + 1)).ffill().bfill()
    return by["u"].to_numpy(), by["v"].to_numpy()


def one(args):
    held, k = args
    with zipfile.ZipFile(ps1.PACKAGE) as z:
        land, t, w = ps1.terrain(z), ps1.thermal(z), ps1.weather(z)
        start = pd.read_csv(z.open("scenario_catalog.csv")).set_index("scenario_id").loc["CAL01", "initial_ignition_cell"]
    t, ignition = t[t["scenario_id"] == "CAL01"], int(start[1:])
    rest = t[t["source_id"] != held]
    test = t[(t["source_id"] == held) & (t["event_step"] > k - 6) & (t["event_step"] <= k)]
    cells = test["cell"].to_numpy()
    fuel = np.vectorize(ps1.FUEL.get)(land["land"])
    u, v = wind_series(w, "CAL01", k)
    old = ps1.front(rest, "CAL01", k, ignition, land["burnable"])
    mid = fire_state.estimate(rest, "CAL01", k, ignition, land["burnable"])
    new = arrival.run(rest, k, ignition, land["burnable"], fuel, land["elevation"], u, v, seed=k)
    grids = {"v3_burning": old[0], "v4_burning": mid["burning"], "v5_burning": new["burning"],
             "v3_affected": old[1], "v4_affected": mid["affected"], "v5_affected": new["affected"]}
    return held, k, (test["value"].to_numpy() >= ps1.HOT), {key: g.ravel()[cells] for key, g in grids.items()}


def main():
    with zipfile.ZipFile(ps1.PACKAGE) as z:
        sources = sorted(ps1.thermal(z).query("scenario_id == 'CAL01'")["source_id"].unique())
    with Pool(8) as pool:
        parts = pool.map(one, [(s, k) for s in sources for k in CUTS], chunksize=1)
    result = {}
    for held in sources:
        mine = [p for p in parts if p[0] == held]
        y = np.concatenate([p[2] for p in mine])
        result[held] = {key: round(float(roc_auc_score(y, np.concatenate([p[3][key] for p in mine]))), 3) for key in mine[0][3]}
    (m2_eval.OUT / "sensors.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
