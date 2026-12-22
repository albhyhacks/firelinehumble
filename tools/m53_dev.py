"""v5.3 development runs (printed + evidence/V53_dev.json): seeds 300-323 of world X. Compares state expansions and forecast heads,
with the estimated state and the true state."""
import os
for n in ("OMP_NUM_THREADS", "NUMBA_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(n, "1")
import json, time, warnings
from multiprocessing import Pool
import numpy as np
from scipy.ndimage import binary_dilation
from sklearn.metrics import average_precision_score
from tools import arrival51, arrival53, fire_state, forecast53, sim2
from tools.m51_eval import overlap
warnings.filterwarnings("ignore")
CUTS = (30, 42, 54)


def skill(y, p):
    z = float(y.mean())
    return 1 - float(np.mean((p - y) ** 2)) / z if z > 0 else None


def fmetrics(truth, p, burnable):
    y, p = truth.ravel()[burnable.ravel()], np.asarray(p).ravel()[burnable.ravel()]
    return {"ap": float(average_precision_score(y, p)) if y.any() else None, "skill": skill(y.astype(float), p), "iou20": overlap(y, np.where(p >= 0.2, 1, 0))["iou"] if y.any() else None}


def one(seed):
    fire = sim2.make(seed, "X")
    rows = []
    near = binary_dilation(fire["barrier"], np.ones((7, 7)))
    for k in CUTS:
        _, aff, n30, n60 = sim2.truth(fire, k)
        t0 = time.time()
        made = arrival51.run(fire["readings"], k, fire["ignition"], fire["burnable"], fire["fuel"], fire["elevation"], fire["wind_u"], fire["wind_v"], seed=k, particles=48)
        secs = time.time() - t0
        row = {"seed": seed, "k": k, "secs": secs, "state": {}, "fc": {}}
        notyet = ~aff & fire["burnable"]
        for name, kw in {"v51": None, "box_.9": dict(expand="box", pe_expand=0.9), "cross_.9": dict(expand="cross", pe_expand=0.9), "cross_.6": dict(expand="cross", pe_expand=0.6), "core_only": dict(expand="none")}.items():
            p = made["affected"] if kw is None else arrival53.fuse(made, fire["readings"], k, fire["burnable"], **kw)["affected"]
            fp_near = float((p[notyet & near] >= 0.5).mean()) if (notyet & near).any() else 0.0
            fp_else = float((p[notyet & ~near] >= 0.5).mean())
            row["state"][name] = {**overlap(aff, p), "fp": float((p[notyet] >= 0.5).mean()), "excess": fp_near - fp_else, "pred": int((p >= 0.5).sum())}
        est = arrival53.fuse(made, fire["readings"], k, fire["burnable"], expand="cross", pe_expand=0.6)
        before_est = float((made["arrival"] <= k - 6).sum())
        sp_est = forecast53.speed_from_growth(float((made["affected"] >= 0.5).sum()), before_est)
        sp_true = forecast53.speed_from_growth(float(aff.sum()), float((fire["arrival"] <= k - 6).sum()))
        wind = (fire["wind_u"][k], fire["wind_v"][k])
        b = fire["burnable"]
        heads = {"model_v51": (made["new30"], made["new60"]), "model_fused": (est["new30"], est["new60"])}
        for sp_name, sp in (("est", sp_est),):
            for spread in (0.3, 0.6):
                heads[f"front_{sp_name}_s{spread}"] = forecast53.head(est["affected"], b, sp, spread=spread)
            heads["front_est_wind"] = forecast53.head(est["affected"], b, sp, wind=wind, gain=0.1, spread=0.5)
        for spread in (0.3, 0.6):
            heads[f"TRUE_state_front_s{spread}"] = forecast53.head(aff, b, sp_true, spread=spread)
        heads["TRUE_state_front_wind"] = forecast53.head(aff, b, sp_true, wind=wind, gain=0.1, spread=0.5)
        heads["est_state_true_speed_s0.6"] = forecast53.head(est["affected"], b, sp_true, spread=0.6)
        heads["avg_model_front_s0.6"] = tuple((x + y) / 2 for x, y in zip((est["new30"], est["new60"]), forecast53.head(est["affected"], b, sp_est, spread=0.6)))
        for name, (p30, p60) in heads.items():
            row["fc"][name] = {"h30": fmetrics(n30, p30, b), "h60": fmetrics(n60, p60, b)}
        try:
            v4 = fire_state.estimate(fire["readings"], "S", k, fire["ignition"], fire["burnable"])
            c30, c60 = fire_state.carry(v4)
            row["fc"]["v4_front_velocity"] = {"h30": fmetrics(n30, c30, b), "h60": fmetrics(n60, c60, b)}
        except Exception as e:
            pass
        rows.append(row)
    return rows


if __name__ == "__main__":
    with Pool(8) as p:
        res = [r for rs in p.map(one, range(300, 324), chunksize=1) for r in rs]
    print("serial-ish secs per run (48 particles, loaded):", round(float(np.mean([r["secs"] for r in res])), 1), "max", round(max(r["secs"] for r in res), 1))
    for name in res[0]["state"]:
        print("STATE", name, {m: round(float(np.mean([r["state"][name][m] for r in res])), 3) for m in ("iou", "precision", "recall", "area_error", "fp", "excess")})
    for name in res[0]["fc"]:
        for h in ("h30", "h60"):
            vals = {m: [r["fc"][name][h][m] for r in res if name in r["fc"] and r["fc"][name][h][m] is not None] for m in ("ap", "skill", "iou20")}
            print("FC", name, h, {m: round(float(np.mean(v)), 3) for m, v in vals.items()})
    json.dump(res, open("docs/v5/evidence/V53_dev.json", "w"), default=float)
