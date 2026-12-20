"""Is the forecast cost of waiting right? python tools/check_advice.py 0-99 runs/dev_waiting

Asks when crews arrive, then plays the real fire with crews that start later. The rule is in PLAN.md, 7.3.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).parent.parent))
from fireline.advice import waiting  # noqa: E402
from fireline.experiment import bootstrap, parse_seeds  # noqa: E402
from fireline.planner import P, Planner  # noqa: E402
from fireline.policies import none  # noqa: E402
from fireline.synthetic import make_map  # noqa: E402
from fireline.world import START, World  # noqa: E402


def burned(snap, seed, wait):
    planner = Planner()
    w = World(snap, seed).run(lambda obs: {} if obs.now < START + wait else planner(obs))
    return int((w.ignition <= START + P["horizon_min"]).sum())


def one(seed):
    snap = make_map(seed, 6)
    plain = World(snap, seed).run(none).ignition
    said = waiting(World(snap, seed).observe())
    if not said or not ((plain > START) & (plain < np.inf)).any():
        return None
    now = burned(snap, seed, 0)
    return {"seed": seed, "waits": [{**a, "real_extra_ha": burned(snap, seed, a["wait"]) - now} for a in said]}


def main(seeds, out):
    with ProcessPoolExecutor() as pool:
        rows = [r for r in pool.map(one, parse_seeds(seeds)) if r]
    result = {"seeds": seeds, "fires": len(rows), "waits": []}
    for k, wait in enumerate(P["advice_waits"]):
        said, real = (np.array([r["waits"][k][name] for r in rows]) for name in ("extra_ha", "real_extra_ha"))
        result["waits"].append({"wait": wait, "forecast_extra_ha": round(float(said.mean()), 2), "real_extra_ha": round(float(real.mean()), 2),
                                "real_95_range": bootstrap(real), "rank_correlation": round(float(spearmanr(said, real)[0]), 3)})
    w = result["waits"][P["advice_waits"].index(60)]
    result["passed"] = w["real_95_range"][0] <= w["forecast_extra_ha"] <= w["real_95_range"][1] and w["rank_correlation"] > 0.5
    print(json.dumps(result, indent=1))
    Path(f"{out}.json").write_text(json.dumps({**result, "rows": rows}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
