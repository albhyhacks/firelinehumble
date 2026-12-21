"""v4 against v3 on simulated fires (PROTOCOL_STATE.md).

    PYTHONPATH=. python tools/state_eval.py dev      seeds 0-19, printed only
    PYTHONPATH=. python tools/state_eval.py test     seeds 1000-1039, once; writes docs/tracks/evidence/STATE/test.json
"""
import json
import sys
import time
from hashlib import sha256
from pathlib import Path

import numpy as np

from tools import fire_state, ps1
from tools import synthetic_fires as S

OUT = Path(__file__).parent.parent / "docs" / "tracks" / "evidence" / "STATE"
CUTS = (18, 30, 42, 54, 66)


def overlap(y, p):
    y, said = np.asarray(y, bool), np.asarray(p) >= 0.5
    both = (y & said).sum()
    return {"iou": both / max((y | said).sum(), 1), "precision": both / max(said.sum(), 1), "recall": both / max(y.sum(), 1),
            "area_error": abs(said.sum() - y.sum()) / max(y.sum(), 1)}


def one(fire, model):
    """Every figure for one fire, pooled over its checkpoints."""
    keep = np.tile(fire["burnable"].ravel(), len(CUTS))
    land = {"burnable": fire["burnable"]}
    got = {name: {key: [] for key in ("burning", "affected", "distance30", "distance60")} for name in ("v3", "v4")}
    got["v4"].update(carry30=[], carry60=[])
    want = {key: [] for key in ("burning", "affected", "new30", "new60")}
    seconds = 0.0
    for k in CUTS:
        for key, value in zip(want, S.truth(fire, k)):
            want[key].append(value.ravel())
        old = ps1.front(fire["readings"], "S", k, fire["ignition"], fire["burnable"])[:2]
        start = time.time()
        made = fire_state.estimate(fire["readings"], "S", k, fire["ignition"], fire["burnable"])
        seconds = max(seconds, time.time() - start)
        for name, (burning, affected) in (("v3", old), ("v4", (made["burning"], made["affected"]))):
            new30, new60 = ps1.by_distance(model, burning, affected, land)
            for key, value in (("burning", burning), ("affected", affected), ("distance30", new30), ("distance60", new60)):
                got[name][key].append(value.ravel())
        for key, value in zip(("carry30", "carry60"), fire_state.carry(made)):
            got["v4"][key].append(value.ravel())
    want = {key: np.concatenate(v)[keep] for key, v in want.items()}
    result = {"seconds": seconds, "spot": fire["spot"], "clustered": fire["clustered"], "weak": fire["weak"]}
    for name, values in got.items():
        v = {key: np.concatenate(x)[keep] for key, x in values.items()}
        result[name] = {key: overlap(want[key], v[key]) for key in ("burning", "affected")}
        for key in v:
            if key[-2:] in ("30", "60"):
                y, p = want[f"new{key[-2:]}"], v[key]
                zero = max(float(y.mean()), 1e-9)
                result[name][key] = {"skill": 1 - float(np.mean((p - y) ** 2)) / zero, "expected_over_true": float(p.sum() / max(y.sum(), 1))}
    return result


def interval(gain, seed=0):
    r = np.random.default_rng(seed)
    means = np.asarray(gain)[r.integers(0, len(gain), (10000, len(gain)))].mean(1)
    return [round(float(np.mean(gain)), 4), round(float(np.quantile(means, 0.025)), 4), round(float(np.quantile(means, 0.975)), 4)]


def summary(rows):
    out = {}
    for name in ("v3", "v4"):
        out[name] = {target: {m: round(float(np.mean([r[name][target][m] for r in rows])), 3) for m in rows[0][name][target]}
                     for target in rows[0][name]}
    pairs = {"burning_iou": ("burning", "iou"), "affected_iou": ("affected", "iou"), "affected_area_error": ("affected", "area_error"),
             "distance30_skill": ("distance30", "skill"), "distance60_skill": ("distance60", "skill")}
    out["gain_v4_over_v3_mean_low_high"] = {key: interval([r["v4"][t][m] - r["v3"][t][m] for r in rows]) for key, (t, m) in pairs.items()}
    return out


def main(which):
    seeds = range(20) if which == "dev" else range(1000, 1040)
    if which == "test" and (OUT / "test.json").exists():
        sys.exit("test seeds already used: evidence/STATE/test.json is kept")
    model = ps1.distance_model()
    rows = [one(S.make(seed), model) for seed in seeds]
    result = {"seeds": [seeds[0], seeds[-1]], "simulated": True, **summary(rows)}
    g = result["gain_v4_over_v3_mean_low_high"]
    result["criteria"] = {"burning_iou_gain_above_0": g["burning_iou"][1] > 0, "affected_iou_not_lower": g["affected_iou"][1] > -0.02,
                          "affected_area_error_smaller": g["affected_area_error"][0] < 0,
                          "distance60_skill_not_lower": g["distance60_skill"][1] >= -0.01}
    result["passes"] = all(result["criteria"].values())
    result["groups"] = {f"{flag}={value}": {"fires": len(sub), **summary(sub)["gain_v4_over_v3_mean_low_high"]}
                        for flag in ("spot", "clustered", "weak") for value in (True, False)
                        if (sub := [r for r in rows if r[flag] == value])}
    result["seconds_per_checkpoint_max"] = round(max(r["seconds"] for r in rows), 2)
    result["code_sha256"] = {f: sha256((Path(__file__).parent / f).read_bytes()).hexdigest()
                             for f in ("fire_state.py", "synthetic_fires.py", "state_eval.py")}
    if which == "test":
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / "test.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({k: result[k] for k in ("v3", "v4", "gain_v4_over_v3_mean_low_high", "passes", "seconds_per_checkpoint_max")}, separators=(",", ":")))


if __name__ == "__main__":
    main(sys.argv[1])
