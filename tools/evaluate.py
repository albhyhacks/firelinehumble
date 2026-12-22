"""Independent evaluator of fire-growth forecasts, and the frozen engine's replay of the development fires.

python tools/evaluate.py splits     writes docs/tracks/splits.json (once, before any calibration)
python tools/evaluate.py baseline   scores the frozen engine and the comparators on every development fire

The scoring is written apart from tools/score_real_fires.py, which stays as it was. All 105 fires have been looked
at before, so every number here is development evidence, never a blind test. The weather and moisture of these fires
were fetched after the fact, so this is an archived-input replay and not a forecast.
"""
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from fireline.engine import BASE, CELL, CHANCE, PARAMS, _spread  # noqa: E402
from fireline.snapshot import N, STEP, load, wind_by_step  # noqa: E402

OUT = ROOT / "docs" / "tracks"
SPLITS = OUT / "splits.json"
FIRES, FOLDS, THRESHOLD, REDRAWS = 200, 5, 0.5, 5000


class EvaluationError(ValueError):
    pass


@dataclass(frozen=True)
class Observed:
    id: str
    start: np.ndarray      # burning when the forecast is issued
    burned: np.ndarray     # mapped as burned at `minute`, start included
    burnable: np.ndarray
    minute: int
    grid: tuple            # (crs, west x, north y, cell metres)
    unknown: np.ndarray = None  # cells nobody saw: they count neither way


@dataclass(frozen=True)
class Predicted:
    id: str
    chance: np.ndarray     # chance of being burned by `minute`
    minute: int
    grid: tuple
    latest_input_min: float  # time of the newest input used, minutes after issue
    mode: str                # "prospective", or "replay" when archived inputs from later are used
    areas: np.ndarray = None  # new burned cells of each simulated fire


def _check(obs, pred):
    if pred.id != obs.id:
        raise EvaluationError(f"forecast of fire {pred.id} scored against fire {obs.id}")
    if pred.grid != obs.grid:
        raise EvaluationError(f"grid differs: {pred.grid} against {obs.grid}")
    if pred.minute != obs.minute:
        raise EvaluationError(f"horizon differs: forecast {pred.minute} min, map {obs.minute} min")
    if pred.chance.shape != obs.burned.shape:
        raise EvaluationError(f"shape differs: {pred.chance.shape} against {obs.burned.shape}")
    if not (np.isfinite(pred.chance).all() and pred.chance.min() >= 0 and pred.chance.max() <= 1):
        raise EvaluationError("chance must be finite and within 0 to 1")
    if pred.mode not in ("prospective", "replay"):
        raise EvaluationError(f"unknown mode {pred.mode}")
    if pred.mode == "prospective" and pred.latest_input_min > 0:
        raise EvaluationError("an input is newer than the issue time: it came after the forecast was issued")


def _iou(said, real):
    union = (said | real).sum()
    return float((said & real).sum() / union) if union else None


def score(obs, pred):
    """Scores of one fire over newly burned ground. None means the score has no meaning for this fire."""
    _check(obs, pred)
    unknown = np.zeros(obs.burned.shape, bool) if obs.unknown is None else obs.unknown
    new = obs.burned & ~obs.start & ~unknown
    use = obs.burnable & ~obs.start & ~unknown
    excluded = new & ~obs.burnable
    y, p = new[use], pred.chance[use]
    said = p >= THRESHOLD
    hit, n = int((said & y).sum()), int(y.sum())
    area = float(np.median(pred.areas) if pred.areas is not None else p.sum())
    return {"id": obs.id, "mode": pred.mode, "minute": obs.minute, "new_cells": n, "excluded_new_cells": int(excluded.sum()),
            "unknown_cells": int(unknown.sum()), "iou": _iou(said, y),
            "iou_counting_excluded": _iou((pred.chance >= THRESHOLD) & use, new),
            "precision": hit / int(said.sum()) if said.any() else None, "recall": hit / n if n else None,
            "average_precision": float(average_precision_score(y, p)) if n else None,
            "brier": float(((p - y) ** 2).mean()), "area_ratio": area / n if n else None}


def score_all(observed, predicted):
    by = {p.id: p for p in predicted}
    ids = [o.id for o in observed]
    if len(by) != len(predicted) or len(set(ids)) != len(ids) or set(by) != set(ids):
        raise EvaluationError("forecasts and maps must cover the same fires, each once")
    return [score(o, by[o.id]) for o in observed]


def summary(rows):
    def mean(k):
        v = [r[k] for r in rows if r[k] is not None]
        return (round(float(np.mean(v)), 4), len(v)) if v else (None, 0)
    ratio = np.array([r["area_ratio"] for r in rows if r["area_ratio"] is not None])
    return {"fires": len(rows), **{k: mean(k)[0] for k in ("iou", "iou_counting_excluded", "precision", "recall", "average_precision", "brier")},
            "fires_with_precision": mean("precision")[1], "median_area_ratio": round(float(np.median(ratio)), 4),
            "median_abs_log_area_ratio": round(float(np.median(np.abs(np.log(np.maximum(ratio, 0.01))))), 4)}


def groups(where, width=N * CELL):
    """Fires whose maps overlap, directly or through others, get one group. `where` is name -> (x, y) of the map."""
    group = {}
    for name in sorted(where):
        if name in group:
            continue
        stack, group[name] = [name], name
        while stack:
            x, y = where[stack.pop()]
            for other in sorted(where):
                if other not in group and abs(where[other][0] - x) < width and abs(where[other][1] - y) < width:
                    group[other] = name
                    stack.append(other)
    return group


def folds(group, k=FOLDS):
    """Deal whole groups to k folds, largest first, in an order fixed by a hash of the group's name."""
    members = {}
    for name, g in group.items():
        members.setdefault(g, []).append(name)
    size, out = [0] * k, {}
    for g in sorted(members, key=lambda g: (-len(members[g]), hashlib.sha256(g.encode()).hexdigest())):
        f = size.index(min(size))
        size[f] += len(members[g])
        out.update({name: f for name in members[g]})
    return out


def gain_range(gain, group, redraws=REDRAWS):
    """95% range of the mean paired gain, redrawing whole groups."""
    gain, group = np.asarray(gain, float), np.asarray(group)
    rows = [np.flatnonzero(group == g) for g in np.unique(group)]
    rng = np.random.default_rng(0)
    means = [gain[np.concatenate([rows[j] for j in rng.integers(0, len(rows), len(rows))])].mean() for _ in range(redraws)]
    return [round(float(v), 4) for v in np.percentile(means, (2.5, 97.5))]


# The development fires.

def paths():
    return sorted(p for part in ("tune", "test") for p in (ROOT / "data" / "real_fires" / part).glob("*.npz") if not p.stem.endswith("_mapped"))


def sources(path):
    return json.loads(path.with_name(f"{path.stem}_sources.json").read_text())


def fire(path):
    """The snapshot and the mapped truth of one development fire."""
    snap, meta = load(path), sources(path)
    with np.load(path.with_name(f"{path.stem}_mapped.npz")) as z:
        burned, minute = z["burned"][0].astype(bool), int(z["minute"][0])
    start = np.zeros((N, N), bool)
    start[tuple(snap.ignition.T)] = True
    return snap, Observed(path.stem, start, burned, snap.burnable, minute, (meta["crs"], meta["x0"], meta["y1"], CELL))


def replay(path, base=BASE, chance=CHANCE, params=PARAMS, seeds=FIRES):
    """The engine on one fire with the given fuel tables. Returns (observed, predicted, seconds)."""
    snap, obs = fire(path)
    end = obs.minute
    wind = np.ascontiguousarray(wind_by_step(snap, end + 1), dtype=np.float64)
    start = np.where(obs.start, 0.0, np.inf)
    cut = np.full((N, N), np.inf)
    began = time.perf_counter()
    runs = np.array([_spread(start, -1.0, snap.elevation, snap.fuel, snap.density, snap.moisture, snap.burnable, wind, cut,
                             s, float(end + 1), params, base, chance, CELL, STEP, False) <= end for s in range(seeds)])
    seconds = time.perf_counter() - began
    areas = (runs & obs.burnable & ~obs.start).sum(axis=(1, 2))
    # The newest wind reading whose value the run used: archived weather from during the fire.
    latest = float(snap.wind_time[snap.wind_time <= end].max())
    return obs, Predicted(obs.id, runs.mean(axis=0), end, obs.grid, latest, "replay" if latest > 0 else "prospective", areas), seconds


def growth_rate(obs):
    """Metres a minute that a disc of the fire's size would have to widen. The only number the disc comparator fits."""
    before, after = obs.start.sum(), (obs.burned | obs.start).sum()
    return float(CELL * (np.sqrt(after / np.pi) - np.sqrt(before / np.pi)) / obs.minute)


def disc(snap, obs, rate):
    r, c = np.mgrid[:N, :N]
    far = CELL * np.min([np.hypot(r - a, c - b) for a, b in snap.ignition], axis=0)
    return Predicted(obs.id, (far <= rate * obs.minute).astype(float), obs.minute, obs.grid, 0, "prospective")


def nothing(obs):
    return Predicted(obs.id, np.zeros((N, N)), obs.minute, obs.grid, 0, "prospective")


def frozen_hashes():
    h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    data = hashlib.sha256()
    for p in paths():
        for q in (p, p.with_suffix(".json"), p.with_name(f"{p.stem}_mapped.npz"), p.with_name(f"{p.stem}_sources.json")):
            data.update(f"{q.name}:{h(q)}\n".encode())
    return {"evaluator": h(__file__), "engine": h(ROOT / "fireline" / "engine.py"), "config": h(ROOT / "config.yaml"), "data": data.hexdigest()}


def make_splits():
    meta = {p.stem: sources(p) for p in paths()}
    group = {}
    for crs in {m["crs"] for m in meta.values()}:
        group.update(groups({n: (m["x0"], m["y1"]) for n, m in meta.items() if m["crs"] == crs}))
    fold = folds(group)
    rows = {p.stem: {"part": p.parent.name, "year": datetime.fromisoformat(meta[p.stem]["start"]).year, "group": group[p.stem],
                     "fold": fold[p.stem]} for p in paths()}
    return {"status": "development only: all of these fires were examined before this sprint", "threshold": THRESHOLD, "seeds": FIRES,
            "folds": FOLDS, "hashes": frozen_hashes(), "fires": rows}


def baseline():
    split = json.loads(SPLITS.read_text())
    assert split["hashes"] == frozen_hashes(), "evaluator, engine, config or data changed since the splits were frozen"
    every = paths()
    with ProcessPoolExecutor() as pool:
        done = list(pool.map(replay, every))
    obs, pred, seconds = map(list, zip(*done))
    fold = [split["fires"][o.id]["fold"] for o in obs]
    rates = [growth_rate(o) for o in obs]
    fitted = [float(np.median([r for r, g in zip(rates, fold) if g != f])) for f in range(FOLDS)]
    models = {"frozen_engine": pred, "no_growth": [nothing(o) for o in obs],
              "disc_fitted": [disc(load(p), o, fitted[f]) for p, o, f in zip(every, obs, fold)]}
    out = {"label": "archived-input replay of development fires", "hashes": split["hashes"], "disc_rate_m_per_min_by_fold": fitted,
           "runtime_ms": {"p50": round(1000 * float(np.median(seconds)), 1), "p95": round(1000 * float(np.percentile(seconds, 95)), 1)},
           "models": {}}
    for name, m in models.items():
        rows = score_all(obs, m)
        part = lambda k: [r for r in rows if split["fires"][r["id"]]["part"] == k]
        out["models"][name] = {"all": summary(rows), "tune_2015_2021": summary(part("tune")), "test_2022_2024": summary(part("test")), "rows": rows}
    where = OUT / "evidence" / "A2" / "baseline.json"
    where.parent.mkdir(parents=True, exist_ok=True)
    where.write_text(json.dumps(out, indent=1))
    print(json.dumps({"runtime_ms": out["runtime_ms"], **{n: {k: v for k, v in m.items() if k != "rows"} for n, m in out["models"].items()}}, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "splits":
        assert not SPLITS.exists(), "the splits are frozen"
        SPLITS.write_text(json.dumps(make_splits(), indent=1))
        print(SPLITS)
    else:
        baseline()
