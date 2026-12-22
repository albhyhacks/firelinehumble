"""Controlled diagnostics for the remaining accuracy bottleneck (docs/v5/DIAG_PROTOCOL.md). Simulated world X, development seeds
100-123 only; nothing here is gated, tuned or promoted.

    PYTHONPATH=. python tools/diag.py variance|information|spots|ablate
"""
import os

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(name, "1")
import json
import sys
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_dilation, label
from sklearn.metrics import roc_auc_score

from tools import arrival, arrival51, diag_variants, sim2
from tools.m51_eval import disconnected, overlap

warnings.filterwarnings("ignore")
OUT = Path(__file__).parent.parent / "docs" / "v5" / "evidence" / "DIAG"
FIRES = list(range(100, 112))
CUTS = (42, 66)


def go(module, fire, k, seed, readings=None, **kw):
    return module.run(fire["readings"] if readings is None else readings, k, fire["ignition"], fire["burnable"], fire["fuel"], fire["elevation"],
                      fire["wind_u"], fire["wind_v"], seed=seed, **kw)


def scores(fire, k, made):
    burning, affected, _, _ = sim2.truth(fire, k)
    spot = disconnected(affected, fire["ignition"])
    notyet = ~affected & fire["burnable"]
    a = made["affected"]
    out = {"affected_iou": overlap(affected, a)["iou"], "burning_iou": overlap(burning, made["burning"])["iou"], "area_error": overlap(affected, a)["area_error"],
           "precision": overlap(affected, a)["precision"], "recall": overlap(affected, a)["recall"], "fp_rate": float((a[notyet] >= 0.5).mean()),
           "true_cells": int(affected.sum()), "pred_cells": int((a >= 0.5).sum())}
    if spot.any():
        out["spot_recall"] = float(((a >= 0.5) & spot).sum() / spot.sum())
    return out


def pool_map(fn, tasks):
    with Pool(8) as p:
        return p.map(fn, tasks, chunksize=1)


# ---- A: random-seed variance
def variance_one(task):
    fire_seed, k = task
    fire = sim2.make(fire_seed, "X")
    rows = {}
    for name, mod in (("v5", arrival), ("v51", arrival51)):
        runs = [go(mod, fire, k, s) for s in range(5)]
        mean = np.mean([r["affected"] for r in runs], 0)
        rows[name] = {"per_seed": [scores(fire, k, r) for r in runs], "ensemble_affected_iou": overlap(sim2.truth(fire, k)[1], mean)["iou"]}
    return {"fire": fire_seed, "k": k, **rows}


# ---- B: sensor information limits
def dense(fire, k, noise, rng):
    """Readings an idealised sensor gives: a quarter of the cells every 6 steps, no delay, no clock offset, no loss."""
    rows = []
    import pandas as pd
    for step in range(6, k + 1, 6):
        truth = sim2.intensity(fire, step)
        pick = rng.random(sim2.N ** 2) < 0.25
        cells = np.flatnonzero(pick)
        value = truth.ravel()[cells] + rng.normal(0, noise, len(cells)) if noise else truth.ravel()[cells]
        rows.append(pd.DataFrame({"scenario_id": "S", "source_id": "IDEAL", "cell": cells, "event_step": step, "available_step": step, "value": np.clip(value, 0, 1), "quality": 1.0}))
    return pd.concat(rows, ignore_index=True)


def information_one(task):
    fire_seed, k = task
    fire = sim2.make(fire_seed, "X")
    rng = np.random.default_rng(fire_seed)
    r = fire["readings"]
    r = r[(r["available_step"] <= k) & (r["event_step"] >= 0)]
    burning, affected, _, _ = sim2.truth(fire, k)
    # coverage: affected cells with at least one reading that arrived by k, at or after the cell's own arrival
    arr = fire["arrival"].ravel()[r["cell"].to_numpy()]
    after = r[(r["event_step"].to_numpy() >= arr)]
    seen_after = np.zeros(sim2.N ** 2, bool)
    seen_after[after["cell"].unique()] = True
    seen_any = np.zeros(sim2.N ** 2, bool)
    seen_any[r["cell"].unique()] = True
    cover = {"affected_cells": int(affected.sum()), "affected_with_reading_after_arrival": int((seen_after & affected.ravel()).sum()),
             "affected_with_any_reading": int((seen_any & affected.ravel()).sum()),
             "all_cells_with_any_reading": float(seen_any.mean())}
    # separability of one reading: burned-and-cool (arrival+burn over) vs unburned, and burning vs unburned, AUC of the raw value
    end = fire["end"].ravel()[r["cell"].to_numpy()]
    t = r["event_step"].to_numpy()
    state = np.where(t < arr, 0, np.where(t < end, 1, 2))
    v = r["value"].to_numpy()
    sep = {}
    for lab, s in (("burning_vs_unburned", 1), ("burned_vs_unburned", 2)):
        m = (state == 0) | (state == s)
        sep[lab] = float(roc_auc_score(state[m] == s, v[m])) if len(np.unique(state[m])) == 2 else None
    out = {"fire": fire_seed, "k": k, "coverage": cover, "separability_auc": sep, "conditions": {}}
    clean = r.assign(value=np.clip(np.where(t - 0 >= 0, sim2.intensity(fire, 0)[0, 0] * 0, 0), 0, 1))     # placeholder, overwritten below
    vals = np.empty(len(r))
    for step in np.unique(t):
        m = t == step
        vals[m] = sim2.intensity(fire, int(step)).ravel()[r["cell"].to_numpy()[m]]
    conds = {"actual": r, "clean_values_same_coverage": r.assign(value=vals), "dense_noisy": dense(fire, k, 0.08, rng), "dense_clean": dense(fire, k, 0.0, rng)}
    for name, rd in conds.items():
        made = go(arrival51, fire, k, k, readings=rd)
        out["conditions"][name] = scores(fire, k, made)
    return out


# ---- C: spot fire detection errors
def spots_one(task):
    fire_seed, k = task
    fire = sim2.make(fire_seed, "X")
    burning, affected, _, _ = sim2.truth(fire, k)
    spot = disconnected(affected, fire["ignition"])
    r = fire["readings"]
    r = r[(r["available_step"] <= k) & (r["event_step"] >= 0)]
    comps, n = label(spot, np.ones((3, 3)))
    arr = fire["arrival"]
    res = {"fire": fire_seed, "k": k, "true_components": []}
    for c in range(1, n + 1):
        m = comps == c
        near = binary_dilation(m, np.ones((5, 5)))
        sub = r[near.ravel()[r["cell"].to_numpy()]]
        hot = sub[(sub["value"] > 0.5) & (sub["event_step"] >= arr.ravel()[sub["cell"].to_numpy()] - 1)]
        res["true_components"].append({"cells": int(m.sum()), "any_reading_near": bool(len(sub)), "hot_reading_near_after_ignition": bool(len(hot)), "hot_readings": int(len(hot))})
    for name, mod in (("v5", arrival), ("v51", arrival51)):
        made = go(mod, fire, k, k)
        pred = made["affected"] >= 0.5
        for comp in res["true_components"]:
            pass
        det = []
        for c in range(1, n + 1):
            m = comps == c
            det.append(float((pred & m).sum() / m.sum()))
        pl, pn = label(pred, np.ones((3, 3)))
        main = pl[fire["ignition"] // sim2.N, fire["ignition"] % sim2.N]
        false_pieces = []
        for c in range(1, pn + 1):
            if c == main:
                continue
            m = pl == c
            false_pieces.append({"cells": int(m.sum()), "true_overlap": float((affected & m).sum() / m.sum())})
        res[name] = {"component_recall": det, "predicted_pieces": false_pieces}
    return res


# ---- E: does the model's own fit tell a good run from a collapsed one? (selection by likelihood, never by truth)
def select_one(task):
    fire_seed, k = task
    fire = sim2.make(fire_seed, "X")
    runs = []
    for seed in range(5):
        made = go(arrival51, fire, k, seed)
        sc = scores(fire, k, made)
        runs.append({"ll_mean": made["ll_mean"], "ll_max": made["ll_max"], "affected_iou": sc["affected_iou"], "area_ratio": sc["pred_cells"] / max(sc["true_cells"], 1),
                     "predicted_cells": sc["pred_cells"], "readings": made["readings"]})
    return {"fire": fire_seed, "k": k, "runs": runs}


# ---- F: ceiling of the model structure: every cell, every 2 steps, no noise, no delay (information complete)
def ceiling_one(task):
    import pandas as pd
    fire_seed, k = task
    fire = sim2.make(fire_seed, "X")
    rows = []
    for step in range(2, k + 1, 2):
        truth = sim2.intensity(fire, step).ravel()
        rows.append(pd.DataFrame({"scenario_id": "S", "source_id": "IDEAL", "cell": np.arange(sim2.N ** 2), "event_step": step, "available_step": step, "value": truth, "quality": 1.0}))
    rd = pd.concat(rows, ignore_index=True)
    out = {"fire": fire_seed, "k": k, "readings": len(rd)}
    for seed in (0, 1):
        for name, mod in (("v5", arrival), ("v51", arrival51)):
            made = go(mod, fire, k, seed, readings=rd)
            out[f"{name}_seed{seed}"] = {**scores(fire, k, made), "ll_mean": made["ll_mean"]}
    return out


# ---- D: ablations
CONFIGS = {"full": {}, "no_flip": {"flip": False}, "no_eps": {"eps": 0.0}, "no_barrier_tol": {"barrier_tol": False}, "no_cluster": {"cluster": False},
           "spots3": {"spots": 3}, "all_off": {"flip": False, "eps": 0.0, "barrier_tol": False, "cluster": False, "spots": 3}}


def ablate_one(task):
    fire_seed, k, seed, cfg, stress = task
    from tools import m51_eval
    fire = sim2.make(fire_seed, "X")
    rd = fire["readings"] if not stress else m51_eval.STRESS[stress](fire["readings"], fire)
    made = go(diag_variants, fire, k, seed, readings=rd, **CONFIGS[cfg])
    return {"fire": fire_seed, "k": k, "seed": seed, "cfg": cfg, "stress": stress, **scores(fire, k, made)}


def main(which):
    OUT.mkdir(parents=True, exist_ok=True)
    if which == "variance":
        res = pool_map(variance_one, [(f, k) for f in FIRES for k in CUTS])
    elif which == "information":
        res = pool_map(information_one, [(f, k) for f in FIRES for k in CUTS])
    elif which == "ceiling":
        res = pool_map(ceiling_one, [(f, 42) for f in range(100, 108)])
    elif which == "select":
        res = pool_map(select_one, [(f, k) for f in range(100, 124) for k in CUTS])
    elif which == "spots":
        res = pool_map(spots_one, [(f, k) for f in range(100, 124) for k in CUTS])
    else:
        tasks = [(f, k, s, c, None) for c in CONFIGS for f in FIRES for k in CUTS for s in range(3)]
        tasks += [(f, k, s, c, "conflicting_source") for c in ("full", "no_flip", "no_eps") for f in FIRES for k in CUTS for s in range(3)]
        res = pool_map(ablate_one, tasks)
    (OUT / f"{which}.json").write_text(json.dumps(res, default=float))
    print("done", which, len(res))


if __name__ == "__main__":
    main(sys.argv[1])
