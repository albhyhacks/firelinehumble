"""Run tactics on the same fires and compare them.

python -m fireline.experiment --seeds 0-99 --out runs/dev_baseline
"""
import argparse
import csv
import json
import math
import subprocess
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

from . import CONFIG, policies
from .planner import Planner
from .snapshot import load
from .synthetic import make_map
from .world import START, World

FIRST_TEST_SEED = 1000
CELL_HA = CONFIG["grid"]["cell_m"] ** 2 / 10_000
FIELDS = ["seed", "policy", "died_early", "burned_ha", "prevented_ha", "contained_min", "cells_cut",
          "distance_km", "edge_reached", "overrun", "value_burned"]


def tactic(name):
    planners = {"planner": Planner, "learning_planner": partial(Planner, learn=True)}
    return planners[name]() if name in planners else getattr(policies, name)


def hidden_speeds(seed):
    """Secret fuel speeds of a world, each 0.5 to 2 times what the planner believes."""
    return 2.0 ** np.random.default_rng([seed, 3]).uniform(-1, 1, len(CONFIG["fuels"]))


def set_speed(factor):
    """Make crews walk and cut faster or slower in this process."""
    CONFIG["crews"]["travel_m_per_min"] *= factor
    CONFIG["crews"]["cut_min"] /= factor


def run_seed(seed, names, crews=CONFIG["synthetic"]["units"], path=None, hidden=False):
    """One row of metrics per policy, all on the same fire. An imported map replaces the synthetic one."""
    snap = load(path) if path else make_map(seed, crews)
    speeds = hidden_speeds(seed) if hidden else None
    plain = World(snap, seed, speeds).run(policies.none)
    late = (plain.ignition > START) & (plain.ignition < np.inf)
    rows = []
    for name in names:
        w = plain if name == "none" else World(snap, seed, speeds).run(tactic(name))
        burned = w.ignition < np.inf
        edge = burned[0].any() or burned[-1].any() or burned[:, 0].any() or burned[:, -1].any()
        rows.append({
            "seed": seed, "policy": name, "died_early": not late.any(),
            "burned_ha": float(burned.sum() * CELL_HA),
            "prevented_ha": float(((plain.ignition < np.inf).sum() - burned.sum()) * CELL_HA),
            "contained_min": w.contained_at, "cells_cut": int((w.cut_time < np.inf).sum()),
            "distance_km": round(sum(u.distance_m for u in w.units) / 1000, 3),
            "edge_reached": bool(edge), "overrun": w.overrun,
            "value_burned": round(float((snap.value * burned).sum() * CELL_HA), 2)})
    return rows


def bootstrap(gain, draws=10_000):
    """95% range of the mean gain in hectares, resampling whole fires."""
    gain = np.asarray(gain, float)
    picks = np.random.default_rng(0).integers(0, len(gain), (draws, len(gain)))
    return [round(float(x), 2) for x in np.percentile(gain[picks].mean(axis=1), [2.5, 97.5])]


def summarise(rows):
    """Compare every policy with the first one, leaving out fires that died before crews started."""
    kept = [r for r in rows if not r["died_early"]]
    names = list(dict.fromkeys(r["policy"] for r in rows))
    base = {r["seed"]: r["burned_ha"] for r in kept if r["policy"] == names[0]}
    out = {"fires": len(base), "died_early": len({r["seed"] for r in rows}) - len(base),
           "compared_with": names[0], "policies": {}}

    def mean(values):
        return round(float(np.mean(values)), 2) if len(values) else None

    for name in names:
        mine = [r for r in kept if r["policy"] == name]
        ha = sorted((r["burned_ha"] for r in mine), reverse=True)
        gain = [base[r["seed"]] - r["burned_ha"] for r in mine]
        held = [r for r in mine if r["contained_min"] is not None]
        out["policies"][name] = {
            "mean_ha": mean(ha), "worst_tenth_ha": mean(ha[:math.ceil(len(ha) / 10)]),
            "mean_gain_ha": mean(gain), "gain_95_range": bootstrap(gain) if gain else None,
            "wins": sum(g > 0 for g in gain), "losses": sum(g < 0 for g in gain), "ties": sum(g == 0 for g in gain),
            "contained": len(held), "mean_contained_min": mean([r["contained_min"] for r in held]),
            "mean_ha_contained": mean([r["burned_ha"] for r in held]),
            "mean_ha_uncontained": mean([r["burned_ha"] for r in mine if r["contained_min"] is None]),
            "mean_cells_cut": mean([r["cells_cut"] for r in mine]),
            "mean_distance_km": mean([r["distance_km"] for r in mine]),
            "edge_reached": sum(r["edge_reached"] for r in mine), "overrun": sum(r["overrun"] for r in mine)}
    return out


def parse_seeds(text):
    seeds = []
    for part in text.split(","):
        lo, _, hi = part.partition("-")
        seeds += range(int(lo), int(hi or lo) + 1)
    return seeds


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0-99")
    ap.add_argument("--policies", nargs="+", default=["none", "nearest"])
    ap.add_argument("--crews", type=int, default=CONFIG["synthetic"]["units"])
    ap.add_argument("--map", help="an imported map, such as data/my_map.npz; seeds then only vary the fire")
    ap.add_argument("--hidden-speeds", action="store_true", help="fuels burn 0.5 to 2 times as fast as believed")
    ap.add_argument("--speed", type=float, default=1.0, help="crew walking and cutting speed factor")
    ap.add_argument("--out", default="runs/dev_baseline")
    ap.add_argument("--final", action="store_true", help="allow test seeds; log the use in PROGRESS.md")
    a = ap.parse_args(argv)
    seeds = parse_seeds(a.seeds)
    if max(seeds) >= FIRST_TEST_SEED and not a.final:
        raise SystemExit("these include test seeds (1000 and above): add --final and log it in PROGRESS.md")

    with ProcessPoolExecutor(initializer=set_speed, initargs=(a.speed,)) as pool:
        rows = [r for rs in pool.map(partial(run_seed, names=a.policies, crews=a.crews, path=a.map, hidden=a.hidden_speeds), seeds) for r in rs]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out.with_suffix(".csv"), "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    commit = subprocess.run(["git", "describe", "--always", "--dirty"], capture_output=True, text=True,
                            cwd=Path(__file__).parent).stdout.strip()
    summary = {"seeds": a.seeds, "map": a.map or "synthetic", "crews": len(load(a.map).units) if a.map else a.crews, "crew_speed": a.speed, "hidden_speeds": a.hidden_speeds, "commit": commit, "config": CONFIG, **summarise(rows)}
    out.with_suffix(".json").write_text(json.dumps(summary, indent=1))

    print(f"{summary['fires']} fires compared, {summary['died_early']} left out (died before crews started). "
          f"Wins and losses are against '{a.policies[0]}'. Saved {out}.csv and .json")
    columns = ["mean_ha", "worst_tenth_ha", "mean_gain_ha", "gain_95_range", "wins", "losses", "ties", "contained", "mean_ha_contained",
               "mean_ha_uncontained"]
    print(" ".join(f"{c:>19}" for c in ["policy", *columns]))
    for name, s in summary["policies"].items():
        print(" ".join(f"{str(v):>19}" for v in [name, *(s[c] for c in columns)]))


if __name__ == "__main__":
    main()
