"""v5.1 against v5, v4 and v3 on SIM2 condition X (docs/v5/PROTOCOL_V51.md).

    PYTHONPATH=. python tools/m51_eval.py dev      seeds 100-123 (condition X), printed only
    PYTHONPATH=. python tools/m51_eval.py test     seeds 5000-5029 (condition X), once; evidence/V51/test.json
"""
import os

for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(name, "1")              # one thread a process: eight fires run side by side
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_dilation, label
from sklearn.metrics import average_precision_score

from tools import arrival, arrival51, fire_state, ps1, sim2

OUT = Path(__file__).parent.parent / "docs" / "v5" / "evidence" / "V51"
CUTS = (18, 30, 42, 54, 66)
MODELS = ("v3", "v4", "v5", "v51")


def overlap(y, p):
    y, said = np.asarray(y, bool), np.asarray(p) >= 0.5
    both = (y & said).sum()
    return {"iou": both / max((y | said).sum(), 1), "precision": both / max(said.sum(), 1), "recall": both / max(y.sum(), 1),
            "area_error": abs(said.sum() - y.sum()) / max(y.sum(), 1)}


def calibration(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    bins = np.digitize(p, [.01, .03, .1, .2, .35, .5, .7])
    return float(sum(abs(p[bins == b].sum() - y[bins == b].sum()) for b in range(8)) / len(y))


def disconnected(affected, ignition):
    """True affected cells in pieces that do not join the main fire (spot fires)."""
    joined, count = label(binary_dilation(affected, np.ones((3, 3))), np.ones((3, 3)))
    main = joined[ignition // sim2.N, ignition % sim2.N]
    return affected & (joined != main)


def estimates(fire, k, model):
    S = "S"
    if model == "v3":
        b, a = ps1.front(fire["readings"], S, k, fire["ignition"], fire["burnable"])[:2]
        return b, a, ps1.by_distance(MODEL, b, a, {"burnable": fire["burnable"]})
    if model == "v4":
        made = fire_state.estimate(fire["readings"], S, k, fire["ignition"], fire["burnable"])
        return made["burning"], made["affected"], tuple(fire_state.carry(made))
    module = arrival51 if model == "v51" else arrival
    made = module.run(fire["readings"], k, fire["ignition"], fire["burnable"], fire["fuel"], fire["elevation"],
                       fire["wind_u"], fire["wind_v"], seed=k)
    return made["burning"], made["affected"], (made["new30"], made["new60"])


def one(task):
    seed, stress = task if isinstance(task, tuple) else (task, None)
    fire = sim2.make(seed, COND)
    if stress:
        fire["readings"] = STRESS[stress](fire["readings"], fire)
    keep = np.tile(fire["burnable"].ravel(), len(CUTS))
    near_barrier = binary_dilation(fire["barrier"], np.ones((7, 7))) & fire["burnable"] & ~np.isfinite(fire["arrival"])
    got = {m: {key: [] for key in ("burning", "affected", "new60")} for m in MODELS}
    want = {key: [] for key in ("burning", "affected", "new60", "spot", "near_barrier", "notyet", "nearzone")}
    seconds = {m: 0.0 for m in MODELS}
    for k in CUTS:
        burning, affected, _, new6 = sim2.truth(fire, k)
        for key, value in (("burning", burning), ("affected", affected), ("new60", new6),
                           ("spot", disconnected(affected, fire["ignition"])), ("near_barrier", near_barrier),
                           ("notyet", ~affected & fire["burnable"]), ("nearzone", binary_dilation(fire["barrier"], np.ones((7, 7))))):
            want[key].append(value.ravel())
        for m in MODELS:
            start = time.time()
            b, a, new = estimates(fire, k, m)
            seconds[m] = max(seconds[m], time.time() - start)
            for key, value in (("burning", b), ("affected", a), ("new60", new[1])):
                got[m][key].append(np.asarray(value).ravel())
    want = {key: np.concatenate(v) for key, v in want.items()}
    result = {"seed": seed, "origins": len(fire["origins"]), "seconds": seconds,
              "has_spot": bool(want["spot"].any()), "layout": fire["layout"]}
    for m in MODELS:
        v = {key: np.concatenate(x) for key, x in got[m].items()}
        r = {t: overlap(want[t][keep], v[t][keep]) for t in ("burning", "affected")}
        r["calibration_affected"] = calibration(want["affected"][keep], v["affected"][keep])
        if want["spot"].any():
            r["spot_recall"] = float(((v["affected"] >= 0.5) & want["spot"]).sum() / want["spot"].sum())
        nb = want["near_barrier"]
        r["barrier_false_alarm"] = float((v["affected"][nb] >= 0.5).mean()) if nb.any() else None
        ny, nz = want["notyet"], want["nearzone"]               # not gated: false alarms next to barriers against false alarms elsewhere
        r["fp_near_barrier_zone"] = float((v["affected"][ny & nz] >= 0.5).mean()) if (ny & nz).any() else None
        r["fp_elsewhere"] = float((v["affected"][ny & ~nz] >= 0.5).mean()) if (ny & ~nz).any() else None
        y, p = want["new60"][keep], v["new60"][keep]
        zero = float(y.mean())                      # a fire with no new cells has no skill to measure: left out (None)
        r["new60"] = {"skill": 1 - float(np.mean((p - y) ** 2)) / zero if zero > 0 else None, "ap": float(average_precision_score(y, p)) if y.any() else None,
                      **{f"{k_}_{n}": v_ for k_, d in (("at50", overlap(y, p)), ("at20", overlap(y, np.where(p >= 0.2, 0.5, 0)))) for n, v_ in d.items()
                         if n != "area_error"}}
        result[m] = r
    return result


COND = "X"
MODEL = ps1.distance_model()


def only(sources_kept):
    return lambda t, fire: t[t["source_id"] == sorted(t["source_id"].unique())[0]]


STRESS = {                                     # applied to the readings after simulation (the estimators see what a user would)
    "silent_2h": lambda t, fire: t[~t["event_step"].between(31, 42)],
    "one_source": only(1),
    "late_packets": lambda t, fire: t.assign(available_step=t["available_step"] + 8),
    "conflicting_source": lambda t, fire: t.assign(value=np.where(t["source_id"] == sorted(t["source_id"].unique())[1], 1 - t["value"], t["value"])),
    "clock_offset": lambda t, fire: t.assign(event_step=np.where(t["source_id"] == sorted(t["source_id"].unique())[2], t["event_step"] + 4, t["event_step"])),
}


def timing(seeds, which="v51"):
    """Wall time of v5 for one checkpoint when nothing else runs: the time gate."""
    out = []
    for seed in seeds:
        fire = sim2.make(seed, COND)
        for k in CUTS:
            start = time.time()
            (arrival51 if which == "v51" else arrival).run(fire["readings"], k, fire["ignition"], fire["burnable"], fire["fuel"], fire["elevation"], fire["wind_u"], fire["wind_v"], seed=k)
            out.append(time.time() - start)
    return {"max": round(max(out), 2), "median": round(float(np.median(out)), 2), "runs": len(out)}


def interval(gain, seed=0):
    gain = np.asarray([g for g in gain if g is not None], float)
    means = gain[np.random.default_rng(seed).integers(0, len(gain), (10000, len(gain)))].mean(1)
    return [round(float(gain.mean()), 4), round(float(np.quantile(means, 0.025)), 4), round(float(np.quantile(means, 0.975)), 4), len(gain)]


def summary(rows):
    def pick(r, m, path):
        v = r[m]
        for p in path:
            v = v.get(p) if v is not None else None
        return v
    paths = {"burning_iou": ("burning", "iou"), "burning_precision": ("burning", "precision"), "burning_recall": ("burning", "recall"),
             "affected_iou": ("affected", "iou"), "affected_precision": ("affected", "precision"), "affected_recall": ("affected", "recall"),
             "affected_area_error": ("affected", "area_error"), "calibration_affected": ("calibration_affected",),
             "fp_near_barrier_zone": ("fp_near_barrier_zone",), "fp_elsewhere": ("fp_elsewhere",), "spot_recall": ("spot_recall",), "barrier_false_alarm": ("barrier_false_alarm",),
             "new60_skill": ("new60", "skill"), "new60_ap": ("new60", "ap"), "new60_at20_iou": ("new60", "at20_iou")}
    out = {"mean": {m: {k: None if not [pick(r, m, p) for r in rows if pick(r, m, p) is not None] else
                        round(float(np.mean([pick(r, m, p) for r in rows if pick(r, m, p) is not None])), 3) for k, p in paths.items()} for m in MODELS}}
    for new, old in (("v51", "v4"), ("v51", "v5"), ("v51", "v3")):
        out[f"gain_{new}_over_{old}"] = {k: interval([None if pick(r, new, p) is None or pick(r, old, p) is None else pick(r, new, p) - pick(r, old, p) for r in rows])
                                         for k, p in paths.items()}
    return out


def main(which):
    seeds = list(range(100, 124)) if which == "dev" else list(range(5000, 5030))
    if which == "test" and (OUT / "test.json").exists():
        sys.exit("test seeds already used: evidence/V51/test.json is kept")
    with Pool(8) as pool:
        rows = pool.map(one, seeds, chunksize=1)
    result = {"seeds": [seeds[0], seeds[-1]], "condition": COND, "simulated": True, **summary(rows)}
    g, h = result["gain_v51_over_v4"], result["gain_v51_over_v5"]
    result["seconds_per_checkpoint_max_parallel"] = {m: round(max(r["seconds"][m] for r in rows), 2) for m in MODELS}
    result["v51_serial_seconds"] = timing(seeds[:6])
    result["fires_with_spot"] = sum(r["has_spot"] for r in rows)
    result["criteria"] = {"1_burning_iou_gain_over_v4_above_0": g["burning_iou"][1] > 0, "2_affected_iou_gain_over_v4_above_0": g["affected_iou"][1] > 0,
                          "3_calibration_not_worse_than_v4_by_0.01": g["calibration_affected"][0] <= 0.01,
                          "4_spot_recall_up_over_v4_precision_not_down_0.05": g["spot_recall"][0] > 0 and g["affected_precision"][0] >= -0.05,
                          "5_barrier_false_alarm_lower_than_v4": g["barrier_false_alarm"][0] < 0,
                          "6_new60_skill_not_below_-0.01_vs_v4": g["new60_skill"][1] >= -0.01,
                          "7_serial_time_at_most_20s": result["v51_serial_seconds"]["max"] <= 20,
                          "9_affected_iou_not_below_v5_by_0.02": h["affected_iou"][1] >= -0.02,
                          "10_affected_area_error_lower_than_v5": h["affected_area_error"][0] < 0,
                          "11_spot_recall_not_below_v5": h["spot_recall"][0] >= 0,
                          "12_barrier_false_alarm_lower_than_v5": h["barrier_false_alarm"][0] < 0}
    if which == "test":
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "test.json").write_text(json.dumps(result, indent=1))
        (OUT / "rows_test.json").write_text(json.dumps(rows, default=float))
    print(json.dumps({"mean": result["mean"], "gain_v51_over_v4": g, "gain_v51_over_v5": h, "seconds": [result["seconds_per_checkpoint_max_parallel"], result["v51_serial_seconds"]],
                      "spots": result["fires_with_spot"], "criteria": result["criteria"]}, indent=0, separators=(",", ":")))


if __name__ == "__main__":
    main(sys.argv[1])
