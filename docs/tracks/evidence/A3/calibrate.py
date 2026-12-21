"""A3: bounded calibration of fuel spread on the development fires, held out by spatial fold.

Run from the repository root, after `python tools/evaluate.py baseline`:
PYTHONPATH=. python docs/tracks/evidence/A3/calibrate.py declare   writes candidates.json, commit it before running
PYTHONPATH=. python docs/tracks/evidence/A3/calibrate.py run

Nothing in the engine or config.yaml changes. A candidate is only other fuel tables handed to the frozen engine.

The speeds come from the earlier unmerged physics branch, as recorded in runs/real_fires_physics.json. Where that
branch got them is not in this checkout, and it was judged on the 2015-2021 fires, so held-out numbers on those
fires flatter these candidates. The result is also reported on 2022-2024 alone.
"""
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from fireline.engine import BASE, CELL, CHANCE, PARAMS, _spread
from fireline.snapshot import STEP
from tests.conftest import flat
from tools.evaluate import FOLDS, ROOT, SPLITS, frozen_hashes, gain_range, paths, replay, score_all, summary

HERE = Path(__file__).parent
WALL_LIMIT = 45 * 60


def declare():
    recorded = json.loads((ROOT / "runs" / "real_fires_physics.json").read_text())["base"]
    dry = [recorded["fuels"][k]["dry"] for k in sorted(recorded["fuels"])]
    top = recorded["spread"]["speed_max"]
    settings = [{"speeds": "dry", "speed_scale": s, "chance_scale": c, "speed_max": top}
                for s, c in product((0.25, 0.35, 0.5, 0.65, 0.8, 1.0), (1.0, 1.5, 2.0))]
    settings += [{"speeds": "present", "speed_scale": 1.0, "chance_scale": c, "speed_max": PARAMS.speed_max} for c in (1.5, 2.0)]
    assert len(settings) == 20
    return {"tables": {"present": BASE.tolist(), "dry": dry}, "present_chance": CHANCE.tolist(), "candidates": settings,
            "selection": "on the other folds: highest mean IoU among settings with median area ratio 0.5 to 2; "
                         "if there is none, the median area ratio closest to 1",
            "go": {"iou_gain_95_low_above": 0, "iou_above_disc": True, "median_area_ratio": [0.5, 2],
                   "average_precision_drop_at_most": 0.02, "brier_rise_at_most": 0.005, "p95_runtime_factor_at_most": 2,
                   "invariants": True},
            "wall_limit_s": WALL_LIMIT, "hashes": frozen_hashes()}


def tables(plan, setting):
    base = np.array(plan["tables"][setting["speeds"]]) * setting["speed_scale"]
    chance = np.minimum(np.array(plan["present_chance"]) * setting["chance_scale"], 0.99)
    return base, chance, PARAMS._replace(speed_max=float(setting["speed_max"]))


def job(args):
    path, plan, setting = args
    return replay(path, *tables(plan, setting))


def warm_seconds(plan, settings, every):
    """Seconds for each fire in one warm process. A pool's first call loads compiled code, which is not engine time."""
    replay(every[0], seeds=2)
    return [replay(p, *(tables(plan, s) if s else (BASE, CHANCE, PARAMS)))[2] for p, s in zip(every, settings)]


def invariants(plan, setting):
    """Physical checks of the engine with one candidate's tables."""
    base, chance, params = tables(plan, setting)

    def grow(snap, seed=1, certain=False):
        start = np.full((64, 64), np.inf)
        start[tuple(snap.ignition.T)] = 0
        return _spread(start, -1.0, snap.elevation, snap.fuel, snap.density, snap.moisture, snap.burnable,
                       np.ascontiguousarray(snap.wind_uv), np.full((64, 64), np.inf), seed, 120.0, params, base, chance,
                       CELL, STEP, certain)

    calm = grow(flat(), certain=True)[1:, 1:]  # centred on the start
    east, west = (grow(flat(wind=(u, 0.0)), certain=True)[1:, 1:] for u in (5.0, -5.0))
    walled = flat()
    walled = type(walled)(**{**walled.__dict__, "blocked": np.arange(64)[None, :].repeat(64, 0) == 40})
    gone = grow(walled, certain=True)
    return {"seeded repeat": bool(np.array_equal(grow(flat()), grow(flat()))),
            "non-burnable stays unburned": bool(np.isinf(gone[:, 40:]).all()),
            "calm flat ground is symmetric": bool(np.allclose(calm, np.rot90(calm)) and np.allclose(calm, calm.T)),
            "reversing the wind mirrors the fire": bool(np.allclose(east, west[:, ::-1])),
            "rates are finite": bool(np.isfinite(base).all() and np.isfinite(chance).all())}


def run():
    plan = json.loads((HERE / "candidates.json").read_text())
    assert plan["hashes"] == frozen_hashes(), "frozen inputs changed since the candidates were declared"
    split = json.loads(SPLITS.read_text())["fires"]
    base = json.loads((ROOT / "docs" / "tracks" / "evidence" / "A2" / "baseline.json").read_text())
    every, began, done = paths(), time.time(), []
    with ProcessPoolExecutor() as pool:
        for i, setting in enumerate(plan["candidates"]):
            assert time.time() - began < plan["wall_limit_s"], f"wall budget spent after {i} settings"
            obs, pred, seconds = map(list, zip(*pool.map(job, [(p, plan, setting) for p in every])))
            done.append({"setting": setting, "rows": score_all(obs, pred), "seconds": seconds})
            s = summary(done[-1]["rows"])
            print(i, setting["speeds"], setting["speed_scale"], setting["chance_scale"],
                  "iou", s["iou"], "area", s["median_area_ratio"], f"{time.time() - began:.0f}s", flush=True)

    ids = [r["id"] for r in done[0]["rows"]]
    fold = np.array([split[i]["fold"] for i in ids])
    chosen, rows, used = [], [None] * len(ids), [None] * len(ids)
    for f in range(FOLDS):
        def rank(k):
            s = summary([r for r, g in zip(done[k]["rows"], fold) if g != f])
            inside = 0.5 <= s["median_area_ratio"] <= 2
            return (inside, s["iou"] if inside else -abs(np.log(max(s["median_area_ratio"], 1e-3))))
        best = max(range(len(done)), key=rank)
        chosen.append(done[best]["setting"])
        for j in np.flatnonzero(fold == f):
            rows[j], used[j] = done[best]["rows"][j], done[best]["setting"]

    frozen, disc = base["models"]["frozen_engine"]["rows"], base["models"]["disc_fitted"]["rows"]
    assert [r["id"] for r in frozen] == ids == [r["id"] for r in disc]

    def compare(part):
        keep = [j for j, i in enumerate(ids) if part is None or split[i]["part"] == part]
        gain = lambda other, k: [rows[j][k] - other[j][k] for j in keep]
        group = [split[ids[j]]["group"] for j in keep]
        return {"candidate": summary([rows[j] for j in keep]), "frozen_engine": summary([frozen[j] for j in keep]),
                "disc_fitted": summary([disc[j] for j in keep]),
                "iou_gain_over_frozen": round(float(np.mean(gain(frozen, "iou"))), 4), "iou_gain_over_frozen_95": gain_range(gain(frozen, "iou"), group),
                "iou_gain_over_disc": round(float(np.mean(gain(disc, "iou"))), 4), "iou_gain_over_disc_95": gain_range(gain(disc, "iou"), group),
                "fires_better_than_frozen": sum(g > 0 for g in gain(frozen, "iou")), "fires_worse_than_frozen": sum(g < 0 for g in gain(frozen, "iou"))}

    before, seconds = warm_seconds(plan, [None] * len(ids), every), warm_seconds(plan, used, every)
    checked = [invariants(plan, s) for s in {json.dumps(c, sort_keys=True): c for c in chosen}.values()]
    out = {"invariants": checked, "label": "development evidence, archived-input replay, held out by spatial fold", "chosen_by_fold": chosen,
           "all": compare(None), "tune_2015_2021": compare("tune"), "test_2022_2024": compare("test"),
           "p95_runtime_ms": round(1000 * float(np.percentile(seconds, 95)), 1), "baseline_p95_runtime_ms": round(1000 * float(np.percentile(before, 95)), 1),
           "wall_s": round(time.time() - began), "settings_run": len(done),
           "every_setting": [{**d["setting"], **summary(d["rows"])} for d in done], "rows": rows}
    a, rule = out["all"], plan["go"]
    out["checks"] = {
        "1 iou gain over frozen engine is above 0": a["iou_gain_over_frozen_95"][0] > rule["iou_gain_95_low_above"],
        "2 iou above fitted disc": a["candidate"]["iou"] > a["disc_fitted"]["iou"],
        "3 median area ratio 0.5 to 2": rule["median_area_ratio"][0] <= a["candidate"]["median_area_ratio"] <= rule["median_area_ratio"][1],
        "4a average precision falls at most 0.02": a["candidate"]["average_precision"] >= a["frozen_engine"]["average_precision"] - rule["average_precision_drop_at_most"],
        "4b brier rises at most 0.005": a["candidate"]["brier"] <= a["frozen_engine"]["brier"] + rule["brier_rise_at_most"],
        "5 p95 runtime at most twice": out["p95_runtime_ms"] <= rule["p95_runtime_factor_at_most"] * out["baseline_p95_runtime_ms"],
        "6 invariants": all(all(c.values()) for c in checked)}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k not in ("rows", "every_setting")}, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "declare":
        where = HERE / "candidates.json"
        assert not where.exists(), "the candidates are declared"
        where.write_text(json.dumps(declare(), indent=1))
        print(where)
    else:
        run()
