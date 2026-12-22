"""Experimental research mode: V0 forecasts from timestamped updates, on replayed fires or imported maps.

    python -m fireline.research --list
    python -m fireline.research --example map:ooty > updates.json      edit it: your perimeters and weather
    python -m fireline.research map:ooty updates.json --horizon 3

Not for firefighting or evacuation. It does not touch the engine, the planner or the running session.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from functools import lru_cache
from pathlib import Path

import numpy as np

from .ingest import IngestError, Log, Record
from .snapshot import load

ROOT = Path(__file__).parent.parent
DIR = ROOT / "data" / "research"
EXAMPLE_TIME = "2026-03-15T12:00:00+05:30"
BEHAVIOUR = "The saved model was fitted on this fire too: this shows behaviour, not accuracy."
UNKNOWN_PLACE = "This map is not from the region the model learned (Portugal): accuracy here is unknown."


class ResearchError(ValueError):
    pass


@lru_cache(maxsize=1)
def engine():
    """The evaluated forecaster, or None when its file is missing or fails the checksum."""
    from tools import forecaster
    return forecaster.load(DIR / "v0.pkl", DIR / "v0.sha256")


def _imported():
    return {p.stem: p for folder in ("organiser", ".") for p in sorted((ROOT / "data" / folder).glob("*.npz"))}


def maps():
    """Replay fires, then every imported map in data/ and data/organiser/."""
    out = []
    for path in sorted((DIR / "fires").glob("*.npz")):
        with np.load(path) as z:
            times = json.loads(str(z["info"]))["times"]
        out.append({"id": f"replay:{path.stem}", "name": f"Replay: {path.stem.replace('_', ' ')}", "steps": len(times)})
    for _, path in sorted(_imported().items()):
        with np.load(path) as z:
            if "fuel" in z.files:
                out.append({"id": f"map:{path.stem}", "name": f"Imported map: {path.stem.replace('_', ' ')}", "steps": 1})
    return out


def _path(map_id):
    if map_id not in {m["id"] for m in maps()}:
        raise ResearchError(f"no such map: {map_id}")
    kind, name = map_id.split(":", 1)
    return kind, DIR / "fires" / f"{name}.npz" if kind == "replay" else _imported()[name]


def replay_fire(path):
    from tools.get_real_fires import fuel_of
    with np.load(path) as z:
        fire = {k: z[k] for k in z.files if k != "info"}
        fire.update(json.loads(str(z["info"])))
    codes = fire.pop("landcover")
    fire["fuel"], fire["density"] = np.zeros(codes.shape, np.int64), np.zeros(codes.shape)
    for code in np.unique(codes):
        fuel, density = fuel_of(str(int(code))) if code else (0, 0.0)
        fire["fuel"][codes == code], fire["density"][codes == code] = fuel, density
    return fire


def map_fire(path, records):
    """The fixed layers of an imported map. The clock starts at the first perimeter record."""
    snap = load(path)
    seen = sorted((r for r in records if r.kind == "perimeter"), key=lambda r: datetime.fromisoformat(r.observed_at))
    first = datetime.fromisoformat(seen[0].observed_at if seen else EXAMPLE_TIME)
    return {"fuel": np.where(snap.burnable, snap.fuel, 0), "density": snap.density, "elevation": snap.elevation,
            "weather_height_m": float(snap.weather["height_m"] if snap.weather else snap.elevation.mean()),
            "t0": first.strftime("%Y-%m-%d %H:%M"), "utc_offset_h": first.utcoffset().total_seconds() / 3600}


def example(map_id, step=0):
    """Records to start from. A replay gives the fire's own up to map `step`; an imported map gives its ignition and wind."""
    from tools import forecaster as F
    kind, path = _path(map_id)
    if kind == "replay":
        fire = replay_fire(path)
        step = int(np.clip(step, 0, len(fire["times"]) - 1))
        t = fire["times"][step]
        records = [F.perimeter_record(fire, i) for i in range(step + 1)] + [F.weather_record(fire, t)]
        issue = F.when(fire, t)
    else:
        snap = load(path)
        u, v = snap.wind_uv[0]
        values = {"wind_speed_ms": round(float(np.hypot(u, v)), 2),
                  "wind_from_deg": round(float(np.degrees(np.arctan2(-u, -v)) % 360), 1),
                  "temp_c": snap.weather["temp_c"] if snap.weather else 30.0,
                  "humidity_pct": snap.weather["humidity"] if snap.weather else 30.0}
        if snap.weather:
            values["days_since_rain"] = snap.weather["dry_days"]
        records = [Record("perimeter", "the map's ignition cells (example)", EXAMPLE_TIME, EXAMPLE_TIME, 100.0, "estimated",
                          {"cells": snap.ignition.tolist()}),
                   Record("weather", "the map's own weather (example)", EXAMPLE_TIME, EXAMPLE_TIME, 25000.0, "estimated", values)]
        issue = EXAMPLE_TIME
    return {"map": map_id, "issue_at": issue, "records": [dict(r.__dict__) for r in records]}


def forecast(map_id, records, issue_at, horizon_h=3):
    """One forecast from the records that had arrived by `issue_at`."""
    kind, path = _path(map_id)
    try:
        log = Log(os.devnull)                       # held in memory: nothing is written
        log.records = [Record(**r) for r in records]
        for r in log.records:
            if r.kind == "perimeter" and not all(isinstance(v, int) for c in r.values["cells"] for v in c):
                raise ResearchError("perimeter cells must be whole numbers")
        fire = replay_fire(path) if kind == "replay" else map_fire(path, log.records)
        made = engine()
        if made is None:
            out, cells, p = {"tier": "abstain", "reasons": ["model file missing or failed its checksum"], "issued_at": issue_at,
                             "horizon_h": horizon_h}, None, None
        else:
            out, cells, p = made.forecast(fire, log, issue_at, horizon_h)
    except (IngestError, TypeError, KeyError, ValueError, OverflowError) as e:
        raise ResearchError(str(e)) from e
    out.update(map=map_id, experimental=True, warning=BEHAVIOUR if kind == "replay" else UNKNOWN_PLACE,
               shape=list(fire["fuel"].shape), burnable=np.flatnonzero(fire["fuel"] > 0).tolist())
    percent = np.zeros(fire["fuel"].shape, np.int64)
    if p is not None:
        percent[cells] = np.rint(100 * p).astype(np.int64)
    burned = [c for r in log.as_of(issue_at) if r.kind == "perimeter" for c in r.values["cells"]] if out["tier"] != "abstain" else []
    out["chance_percent"] = percent.ravel().tolist()
    out["burned"] = sorted({r * fire["fuel"].shape[1] + c for r, c in burned})
    return out


def outcome(map_id, step, horizon_h):
    """Replay only, asked for apart and after: the cells the maps show burned by the end of the window."""
    kind, path = _path(map_id)
    if kind != "replay":
        raise ResearchError("only a replayed fire has a known outcome")
    fire = replay_fire(path)
    end = fire["times"][int(np.clip(step, 0, len(fire["times"]) - 1))] + 60 * horizon_h
    return {"burned": np.flatnonzero(np.nan_to_num(fire["arrival"], nan=np.inf) <= end).tolist()}


def ignition():
    """The leak-free research ignition model on the Ooty map, with the weather of the day before. None when not built."""
    import joblib

    from .ai_region import FEATURES, _chance
    model_path, inputs = ROOT / "data" / "ignition_research.joblib", ROOT / "data" / "ooty_fire_asof.npz"
    if not (model_path.exists() and inputs.exists()):
        return None
    model = joblib.load(model_path)
    with np.load(inputs, allow_pickle=False) as z:
        if model["features"] != FEATURES or list(z["features"]) != FEATURES:
            raise ResearchError("ignition model and inputs were made for different features")
        chance = _chance(model, z["x"].astype(float))       # the live wind is not put in: training used the day before's
        return {"chance": chance.reshape(64, 64), "valid_date": str(z["valid_date"]), "weather_date": str(z["weather_date"])}


# ---------- experimental comparison of fire-state estimates (docs/tracks/PROTOCOL_STATE.md); read-only, beside everything else

STATE_STEPS = (18, 30, 42, 54, 66)


def state_sources():
    """Simulated fires (truth known, offline) and, when the organisers' package is here, its scenarios (no truth)."""
    from tools import ps1
    out = [{"id": f"sim:{seed}", "name": f"Simulated fire {seed}"} for seed in range(1000, 1006)]
    if ps1.PACKAGE.exists():
        out += [{"id": f"organiser:{n}", "name": f"Organiser inputs: {n}"} for n in ("CAL01", "BLIND01", "BLIND02")]
    return out


@lru_cache(maxsize=1)
def _package():
    import zipfile

    import pandas as pd

    from tools import ps1
    with zipfile.ZipFile(ps1.PACKAGE) as z:
        catalog = pd.read_csv(z.open("scenario_catalog.csv")).set_index("scenario_id")
        return ps1.terrain(z), ps1.thermal(z), catalog


@lru_cache(maxsize=64)
def state_compare(source, step):
    """Current (v3) and experimental (v4) estimates from the same packets, each with its 60-minute forecast."""
    if source not in {s["id"] for s in state_sources()} or step not in STATE_STEPS:
        raise ResearchError(f"no such source or step: {source}, {step}")
    from tools import fire_state, ps1
    from tools import synthetic_fires
    kind, name = source.split(":")
    if kind == "sim":
        fire = synthetic_fires.make(int(name))
        readings, scenario, ignition, burnable = fire["readings"], "S", fire["ignition"], fire["burnable"]
    else:
        land, readings, catalog = _package()
        scenario, ignition, burnable = name, int(catalog.loc[name, "initial_ignition_cell"][1:]), land["burnable"]
    burning, affected = ps1.front(readings, scenario, step, ignition, burnable)[:2]
    made = fire_state.estimate(readings, scenario, step, ignition, burnable)
    north_up = lambda grid: np.flipud(np.round(np.asarray(grid, float), 3)).ravel().tolist()
    panel = lambda title, b, a, new: {"title": title, "burning": north_up(b), "affected": north_up(a),
                                      "new60": None if new is None else north_up(new),
                                      "burning_cells": int((np.asarray(b) >= 0.5).sum()), "affected_cells": int((np.asarray(a) >= 0.5).sum())}
    panels = [panel("Current estimate (v3) + distance model", burning, affected,
                    ps1.by_distance(ps1.distance_model(), burning, affected, {"burnable": burnable})[1]),
              panel("Experimental (v4) + front velocity", made["burning"], made["affected"], fire_state.carry(made)[1])]
    if kind == "sim":
        true_burning, true_affected, _, new60 = synthetic_fires.truth(fire, step)
        panels.insert(0, panel("Simulated truth", true_burning, true_affected, new60))
    return {"experimental": True, "simulated": kind == "sim", "source": source, "step": step, "minutes": step * 10,
            "burnable": north_up(burnable), "panels": panels}


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("map", nargs="?")
    a.add_argument("updates", nargs="?")
    a.add_argument("--horizon", type=int, default=3)
    a.add_argument("--list", action="store_true")
    a.add_argument("--example", metavar="MAP")
    a.add_argument("--step", type=int, default=0)
    o = a.parse_args(argv)
    try:
        if o.list:
            print("\n".join(f"{m['id']:32} {m['steps']} maps" for m in maps()))
        elif o.example:
            print(json.dumps(example(o.example, o.step)))
        elif o.map and o.updates:
            given = json.loads(Path(o.updates).read_text())
            out = forecast(o.map, given["records"], given["issue_at"], o.horizon)
            out["cells_over_10_percent"] = int(sum(v >= 10 for v in out.pop("chance_percent")))
            out["burned_cells"] = len(out.pop("burned"))
            out.pop("burnable"), out.pop("shape")
            print(json.dumps(out, indent=1))
        else:
            a.print_help()
    except (ResearchError, OSError, KeyError, ValueError) as e:
        sys.exit(f"Cannot forecast: {e}")


if __name__ == "__main__":
    main()
