"""Sending crews only when needed, against sending all: python tools/check_reserve.py 0-99 runs/dev_reserve (PLAN.md 7.4)"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from fireline.advice import Reserve  # noqa: E402
from fireline.experiment import bootstrap, parse_seeds  # noqa: E402
from fireline.planner import Planner  # noqa: E402
from fireline.policies import none  # noqa: E402
from fireline.synthetic import make_map  # noqa: E402
from fireline.world import END, START, World  # noqa: E402


def one(seed):
    snap = make_map(seed, 6)
    plain = World(snap, seed).run(none).ignition
    if not ((plain > START) & (plain < np.inf)).any():
        return None
    reserve = Reserve()
    a, b = World(snap, seed).run(Planner()), World(snap, seed).run(reserve)
    return {"seed": seed, "all_ha": int((a.ignition < np.inf).sum()), "reserve_ha": int((b.ignition < np.inf).sum()),
            "all_hours": 6 * ((a.contained_at or END) - START) / 60, "reserve_hours": reserve.crew_minutes / 60,
            "sent": len(reserve.sent), "contained": [a.contained_at is not None, b.contained_at is not None], "overrun": b.overrun}


def main(seeds, out):
    with ProcessPoolExecutor() as pool:
        rows = [r for r in pool.map(one, parse_seeds(seeds)) if r]
    extra = np.array([r["reserve_ha"] - r["all_ha"] for r in rows])
    hours = [sum(r[k] for r in rows) / len(rows) for k in ("all_hours", "reserve_hours")]
    result = {"seeds": seeds, "fires": len(rows), "all_ha": round(float(np.mean([r["all_ha"] for r in rows])), 2),
              "reserve_ha": round(float(np.mean([r["reserve_ha"] for r in rows])), 2), "extra_ha": round(float(extra.mean()), 2),
              "extra_95_range": bootstrap(extra), "crew_hours": [round(h, 2) for h in hours], "saved_share": round(1 - hours[1] / hours[0], 3),
              "mean_sent": round(float(np.mean([r["sent"] for r in rows])), 2),
              "contained": [sum(r["contained"][k] for r in rows) for k in (0, 1)], "overrun": sum(r["overrun"] for r in rows)}
    result["passed"] = result["saved_share"] >= 0.2 and result["extra_95_range"][1] < 1
    print(json.dumps(result, indent=1))
    Path(f"{out}.json").write_text(json.dumps({**result, "rows": rows}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
