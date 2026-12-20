"""Is the advice on waiting and on crew numbers right? python tools/check_advice.py 0-99 runs/dev_advice

Asks for advice when crews arrive, then plays the real fire with crews that start later, or with fewer crews.
The rules it is judged by are in PLAN.md, 7.3 and 7.4.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).parent.parent))
from fireline import CONFIG  # noqa: E402
from fireline.advice import advise  # noqa: E402
from fireline.experiment import bootstrap, parse_seeds  # noqa: E402
from fireline.planner import P, Planner  # noqa: E402
from fireline.policies import none  # noqa: E402
from fireline.synthetic import make_map  # noqa: E402
from fireline.world import END, START, World  # noqa: E402


def play(snap, seed, wait=0, only=None):
    planner = Planner(only=only)
    w = World(snap, seed).run(lambda obs: {} if obs.now < START + wait else planner(obs))
    end = END if w.contained_at is None else w.contained_at
    return {"ha_6h": int((w.ignition <= START + P["horizon_min"]).sum()), "ha": int((w.ignition < np.inf).sum()),
            "crew_hours": len(snap.units) * (end - START) / 60, "overrun": w.overrun, "contained": w.contained_at is not None}


def one(seed):
    snap = make_map(seed, 6)
    fire = World(snap, seed)
    plain = World(snap, seed).run(none).ignition
    advice = advise(fire.observe())
    if advice is None or not ((plain > START) & (plain < np.inf)).any():
        return None
    row = {"seed": seed, "advice": advice, "wait": {w["wait"]: play(snap, seed, w["wait"]) for w in advice["waits"]},
           "advised": play(replace(snap, units=[u for u in snap.units if u["id"] in advice["send"]]), seed)}
    if advice["attack_until"]:
        row["flip"] = {k: play(snap, seed, advice["attack_until"], k) for k in ("ATTACK", "FALL BACK")}
    return row


def main(seeds, out):
    with ProcessPoolExecutor() as pool:
        rows = [r for r in pool.map(one, parse_seeds(seeds)) if r]
    result = {"seeds": seeds, "fires": len(rows), "waiting": {}, "config": CONFIG["planner"]}
    for k, wait in enumerate(P["advice_waits"], 1):
        said = np.array([r["advice"]["waits"][k]["ha"] - r["advice"]["waits"][0]["ha"] for r in rows])
        real = np.array([r["wait"][wait]["ha_6h"] - r["wait"][0]["ha_6h"] for r in rows])
        result["waiting"][wait] = {"forecast_extra_ha": round(said.mean(), 2), "real_extra_ha": round(real.mean(), 2),
                                   "real_95_range": bootstrap(real), "rank_correlation": round(spearmanr(said, real)[0], 3)}
    extra = np.array([r["advised"]["ha"] - r["wait"][0]["ha"] for r in rows])
    hours = np.array([[r["wait"][0]["crew_hours"], r["advised"]["crew_hours"]] for r in rows])
    result["crews"] = {"advised": {n: sum(r["advice"]["enough"] == n for r in rows) for n in range(1, 7)},
                       "extra_ha": round(extra.mean(), 2), "extra_95_range": bootstrap(extra),
                       "burned_ha": [float(np.mean([r["wait"][0]["ha"] for r in rows]).round(2)), float(np.mean([r["advised"]["ha"] for r in rows]).round(2))],
                       "crew_hours": hours.mean(axis=0).round(2).tolist(), "saved_share": round(1 - hours[:, 1].sum() / hours[:, 0].sum(), 3),
                       "contained": [sum(r["wait"][0]["contained"] for r in rows), sum(r["advised"]["contained"] for r in rows)],
                       "overrun": sum(r["advised"]["overrun"] for r in rows)}
    flips = [r for r in rows if "flip" in r]
    worse = np.array([r["flip"]["ATTACK"]["ha"] - r["flip"]["FALL BACK"]["ha"] for r in flips])
    result["deadline"] = {"fires": len(flips), "attack_worse_by_ha": round(worse.mean(), 2) if len(flips) else None,
                          "range": bootstrap(worse) if len(flips) else None}
    w60 = result["waiting"][60]
    c = result["crews"]
    result["passed"] = {
        "waiting": bool(w60["real_95_range"][0] <= w60["forecast_extra_ha"] <= w60["real_95_range"][1] and w60["rank_correlation"] > 0.5),
        "deadline": bool(len(flips) and result["deadline"]["range"][0] > 0),
        "crews": bool(c["saved_share"] >= 0.2 and c["extra_95_range"][1] < 1)}
    result["rows"] = [{k: str(v) if k == "advice" else v for k, v in r.items()} for r in rows]
    Path(f"{out}.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k not in ("rows", "config")}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
