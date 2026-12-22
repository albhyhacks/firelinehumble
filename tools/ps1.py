"""The organisers' wind-shift package to forecasts, with nothing learned from it (docs/tracks/PROTOCOL_PS1V2.md).

    PYTHONPATH=. python tools/ps1.py [package.zip] [--app]      app environment, offline. Never reads calibration_truth.csv

Writes datasets/processed/ps1v3/ (one prediction file per candidate, states, manifest), data/organiser/ps1.npz (research
mode lists it; with --app also data/) and docs/tracks/evidence/PS1v3/manifest.json.
"""
import json
import pickle
import sys
import time
import zipfile
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import binary_fill_holes, distance_transform_edt, label, uniform_filter
from scipy.special import expit, logit

from fireline.ai import air
from fireline.engine import BASE, CELL, CHANCE, PARAMS, _spread
from fireline.snapshot import LAYERS, Snapshot, save
from tools import progression as P

ROOT = Path(__file__).parent.parent
PACKAGE = ROOT / "PS1_THE_BLACKOUT_Wind_Shift_Datasets.zip"
MADE = ROOT / "datasets" / "processed" / "ps1v3"
OUT = ROOT / "docs" / "tracks" / "evidence" / "PS1v3"
N = 64
FUEL = {"forest": 3, "grass": 1, "shrub": 2, "rock": 0}          # our classes; "forest" taken as dry forest
HOT, QUALITY_FLOOR, BURN_STEPS, BURN_RANGE, SEEDS = 0.70, 0.1, 9, (3, 18), 30
CANDIDATES = ("none", "distance", "engine", "trees_lite")
LITE = ROOT / "data" / "research" / "v0lite.pkl"


def primary():
    """Chosen on Portuguese data only: V0-lite if it passed its gate against distance, else distance (evidence/H1)."""
    path = ROOT / "docs" / "tracks" / "evidence" / "V0lite" / "results.json"
    return "trees_lite" if json.loads(path.read_text())["passes"] else "distance"


def speed_ms(value, unit):
    v = np.where(unit == "km/h", value / 3.6, value)
    return np.where((value >= 0) & (v <= 60), v, np.nan)


def terrain(z):
    t = pd.read_csv(z.open("core_reference/terrain.csv")).drop_duplicates().sort_values("cell_id")
    assert len(t) == N * N and t["cell_id"].nunique() == N * N, "terrain must give every cell once"
    t = t.replace(-999.0, np.nan)
    t["elevation"] = np.where(t["elevation_unit"] == "ft", t["elevation"] * 0.3048, t["elevation"])
    for c in ("fuel_density", "fuel_moisture"):
        t.loc[(t[c] < 0) | (t[c] > 1), c] = np.nan
        t[c] = t[c].fillna(t.groupby("land_cover")[c].transform("median"))
    index = t["cell_id"].str[1:].astype(int)
    assert (index == np.arange(N * N)).all() and (t["x_m"] == 100 * (index % N)).all() and (t["y_m"] == 100 * (index // N)).all()
    grid = lambda c: t[c].to_numpy().reshape(N, N)        # [y, x], y towards north
    return {"elevation": grid("elevation"), "density": grid("fuel_density"), "moisture": grid("fuel_moisture"),
            "land": grid("land_cover"), "burnable": grid("land_cover") != "rock"}


def thermal(z):
    """One row per reading of a source, cell and time: the valid ones, as a fraction."""
    d = pd.read_csv(z.open("thermal_packets.csv")).drop_duplicates(["scenario_id", "packet_id"])
    top = np.where(d["thermal_unit"] == "pct", 100.0, 1.0)
    ok = d["thermal_value"].between(0, top)
    d = d[ok].assign(value=(d["thermal_value"] / top)[ok], cell=d["cell_id"][ok].str[1:].astype(int),
                     quality=d["quality_hint"][ok].fillna(0).clip(QUALITY_FLOOR, 1))
    return d[["scenario_id", "source_id", "cell", "event_step", "available_step", "value", "quality"]]


def weather(z):
    w = pd.read_csv(z.open("weather_packets.csv")).drop_duplicates(["scenario_id", "packet_id"])
    w["speed"] = speed_ms(w["wind_speed"], w["speed_unit"])
    w.loc[~w["wind_from_deg"].between(0, 360), "wind_from_deg"] = np.nan
    a = np.radians(w["wind_from_deg"])
    w["u"], w["v"] = -w["speed"] * np.sin(a), -w["speed"] * np.cos(a)        # towards east, towards north
    w.loc[~w["temp_c"].between(-40, 60), "temp_c"] = np.nan
    w.loc[~w["humidity_pct"].between(0, 100), "humidity_pct"] = np.nan
    return w


def weather_at(w, scenario, k):
    """Median of the newest three event steps that had arrived by step k. A median is not moved by a spike."""
    known = w[(w["scenario_id"] == scenario) & (w["available_step"] <= k)]
    newest = lambda c: known[known[c].notna() & (known["event_step"] > known.loc[known[c].notna(), "event_step"].max() - 3)][c]
    return {c: float(newest(c).median()) for c in ("u", "v", "temp_c", "humidity_pct")}


def fuse(t, scenario, k, ignition, burnable):
    """The fire as the readings that had arrived by step k show it.

    Returns chance burning, chance affected (grids), and per cell the age of the last reading (-1: never seen), the number
    of sources that saw it, and the burn duration used.
    """
    d = t[(t["scenario_id"] == scenario) & (t["available_step"] <= k)]
    d = d.assign(wv=d["value"] * d["quality"])
    at = d.groupby(["cell", "event_step"])[["wv", "quality"]].sum()     # sources agree by quality weight
    at = at.assign(value=at["wv"] / at["quality"], hot=lambda a: a["value"] >= HOT).reset_index()
    hot = at[at["hot"]].groupby("cell").agg(first=("event_step", "min"), last=("event_step", "max"), times=("event_step", "size"),
                                            quality=("quality", "max"))
    last_seen = at.groupby("cell")["event_step"].max()
    # how long a cell stays hot: first cool reading after the last hot one, minus the first hot one
    cool = at[~at["hot"]].join(hot[["first", "last"]], on="cell", how="inner").reset_index(drop=True)
    ended = cool[cool["event_step"] > cool["last"]].groupby("cell").agg(cooled=("event_step", "min"), first=("first", "first"),
                                                                        last=("last", "first"))
    spans = ((ended["cooled"] + ended["last"]) / 2 - ended["first"])
    duration = float(np.clip(spans.median(), *BURN_RANGE)) if len(spans) >= 10 else float(BURN_STEPS)

    affected, burning, age = np.zeros(N * N), np.zeros(N * N), np.full(N * N, -1.0)
    sources = np.zeros(N * N, int)
    seen = d.groupby("cell")["source_id"].nunique()
    sources[seen.index] = seen
    age[last_seen.index] = k - last_seen
    sure = np.where(hot["times"] >= 2, 0.95, 0.5 + 0.4 * hot["quality"].clip(0, 1))
    affected[hot.index] = sure
    left = np.clip(1 - (k - hot["first"]) / duration, 0.1, 1.0)
    left = np.where(hot.index.isin(ended.index), 0.05, left)
    burning[hot.index] = sure * left
    affected[ignition] = 1.0

    a, b = affected.reshape(N, N), burning.reshape(N, N)
    was_seen = age.reshape(N, N) >= 0
    fresh_cool = (age.reshape(N, N) >= 0) & (age.reshape(N, N) <= 6) & (a == 0)
    near = uniform_filter((a >= 0.5).astype(float), 3, mode="constant") * 9 / 8      # share of the neighbours affected
    inside = binary_fill_holes(a >= 0.5) & (a < 0.5)
    # Silence is not proof of no fire: an unseen or long unseen cell takes after its neighbours.
    unknown = (a == 0) & ~fresh_cool
    a = np.where(unknown & inside, 0.8, np.where(unknown, 0.5 * np.minimum(near, 1), a))
    b = np.where((affected.reshape(N, N) == 0) & ~was_seen, 0.3 * uniform_filter(b, 3, mode="constant"), b)
    a = np.where(fresh_cool, 0.02, a)
    a = np.where(np.abs(a) < 1e-9, 0.0, np.clip(a, 0, 1)) * burnable           # filters leave values like -2e-17
    b = np.minimum(np.clip(b, 0, 1), a)
    return b, a, age.reshape(N, N), sources.reshape(N, N), duration


WINDOW, AROUND, HOT_IN_FIRE, PRIOR = 6, 5, 0.5, 0.02


def front(t, scenario, k, ignition, burnable):
    """v3 (protocol addendum 2): the same outputs as fuse, but a lone hot reading is taken for the noise it may be."""
    d = t[(t["scenario_id"] == scenario) & (t["available_step"] <= k)]
    d = d.assign(wv=d["value"] * d["quality"])
    at = d.groupby(["cell", "event_step"])[["wv", "quality"]].sum()
    at = at.assign(hot=at["wv"] / at["quality"] >= HOT).reset_index()
    cell, step, hot = at["cell"].to_numpy(), at["event_step"].to_numpy(), at["hot"].to_numpy()
    y0, x0 = divmod(ignition, N)
    unreachable = np.hypot(cell // N - y0, cell % N - x0) > step
    noise = max(float(hot[unreachable].mean()), 0.01) if unreachable.sum() >= 30 else 0.05

    def around(mask):
        grid = np.zeros(N * N)
        np.add.at(grid, cell[mask], 1)
        return np.rint(uniform_filter(grid.reshape(N, N), AROUND, mode="constant") * AROUND**2)

    ever, newest = np.zeros((N, N)), np.zeros((N, N))
    window = (k - step) // WINDOW
    for w in range(int(window.max()) + 1 if len(window) else 0):
        n, h = around(window == w), around((window == w) & hot)
        odds = h * np.log(HOT_IN_FIRE / noise) + (n - h) * np.log((1 - HOT_IN_FIRE) / (1 - noise)) + logit(PRIOR)
        p = np.where(n > 0, expit(odds), 0.0)
        ever = np.maximum(ever, p)
        if w == 0:
            newest = p
    mask = ever >= 0.5
    mask[y0, x0] = True
    parts = label(mask, np.ones((3, 3)))[0]
    near = np.unique(parts[max(y0 - 2, 0):y0 + 3, max(x0 - 2, 0):x0 + 3])
    fire = binary_fill_holes(np.isin(parts, near[near > 0]))
    a = np.where(fire, np.maximum(ever, 0.9), 0.1 * ever) * burnable
    a[y0, x0] = 1.0
    b = np.minimum(np.where(fire, newest, 0.1 * newest), a)
    last = np.full(N * N, -1.0)
    seen = at.groupby("cell")["event_step"].max()
    last[seen.index] = k - seen
    sources = np.zeros(N * N, int)
    count = d.groupby("cell")["source_id"].nunique()
    sources[count.index] = count
    return b, a, last.reshape(N, N), sources.reshape(N, N), float(WINDOW)


def estimator():
    """front (v3) if it passed its truth-free gate, else fuse (v2)."""
    path = OUT.parent / "PS1v3" / "gate.json"
    return front if path.exists() and json.loads(path.read_text())["passes"] else fuse


def provenance(t, scenario, k, age):
    """Per cell: which sources' readings had arrived, and how many steps ago the newest one was made (-1: never seen)."""
    d = t[(t["scenario_id"] == scenario) & (t["available_step"] <= k)]
    names = d.groupby("cell")["source_id"].agg(lambda s: "+".join(sorted(set(s))))
    said = np.full(N * N, "", dtype=object)
    said[names.index] = names
    return pd.DataFrame({"scenario_id": scenario, "cutoff_step": k, "cell_id": [f"C{i:04d}" for i in range(N * N)],
                         "sources": said, "newest_reading_age_steps": age.ravel().astype(int)})


def distance_model():
    blob = (ROOT / "data" / "research" / "v0.pkl").read_bytes()
    assert sha256(blob).hexdigest() == (ROOT / "data" / "research" / "v0.sha256").read_text().strip(), "model file changed"
    return pickle.loads(blob)["fitted"]["distance only"]


def by_distance(model, burning, affected, land):
    """New-affected chances at 30 and 60 minutes from distance to the affected area alone."""
    seen = affected >= 0.5
    if not seen.any():
        return np.zeros((N, N)), np.zeros((N, N))
    far = distance_transform_edt(~seen) * CELL
    cells = ~seen & land["burnable"]
    hour = np.zeros((N, N))
    if not cells.any():
        return hour, hour.copy()
    hour[cells] = model.predict_proba(np.c_[np.log(far[cells]), np.zeros(cells.sum())])[:, 1]      # log(1 h) = 0
    hour *= (1 - affected) * land["burnable"]
    half = 1 - np.sqrt(1 - hour)        # assumption: a constant hazard over the hour
    return half, hour


def lite_model():
    blob = LITE.read_bytes()
    assert sha256(blob).hexdigest() == LITE.with_suffix(".sha256").read_text().strip(), "model file changed"
    return pickle.loads(blob)


def by_trees(lite, before, affected, land, wx, k):
    """V0-lite at 30 and 60 minutes, fed by the same feature code it was trained with.

    `before` is the affected chance as it stood six steps earlier: the two states stand in for two perimeter maps.
    """
    north = lambda a: np.flipud(a).copy()                       # the feature code has row 0 north
    was, now = north(before >= 0.5), north(affected >= 0.5)
    zero = np.zeros((N, N))
    if not now.any():
        return zero, zero
    then, at = 10.0 * (k - 6), 10.0 * k
    arrival = np.full((N, N), np.nan)
    arrival[now] = at
    arrival[was & now] = then
    times = [then, at] if (was & now).any() else [at]
    fire = {"arrival": arrival, "times": times, "t0": "2000-01-01 12:00", "weather_height_m": float(land["elevation"].mean()),
            "elevation": north(land["elevation"]), "density": north(land["density"]),
            "fuel": north(np.where(land["burnable"], np.vectorize(FUEL.get)(land["land"]), 0))}
    known = P.state(fire, len(times) - 1)
    cells, far, near = P.candidates(fire, known, 1.0)
    hour = np.zeros((N, N))
    if cells.any():
        air_ = {"u": wx["u"], "v": wx["v"], "temp": wx["temp_c"], "humidity": wx["humidity_pct"],
                "gust": 0.0, "days_since_rain": 0.0, "rain_30d": 0.0}                    # the zeros: columns it does not see
        x = P.features(fire, 1.0, cells, far, near, known, air_)
        hour[cells] = lite["model"].predict_proba(x[:, lite["keep"]].astype(np.float16).astype(np.float32))[:, 1]
    hour = np.flipud(hour) * (1 - affected) * land["burnable"]
    return 1 - np.sqrt(1 - hour), hour


def by_engine(burning, affected, land, wx):
    """Share of stock-engine fires, lit at the cells estimated burning, that reach each cell in 30 and 60 minutes."""
    lit = np.where((burning >= 0.5) & land["burnable"], 0.0, np.inf)
    if not np.isfinite(lit).any():
        return np.zeros((N, N)), np.zeros((N, N))
    fuel = np.where(land["burnable"], np.vectorize(FUEL.get)(land["land"]), 0)
    fuel = np.where((affected >= 0.5) & (burning < 0.5), 0, fuel)                  # burned out: cannot light again
    dead = air(wx["temp_c"], wx["humidity_pct"], 0.0, 0.0)[2]
    wet = np.full((N, N), max(float(dead), 0.01))
    wind, cut = np.array([[wx["u"], wx["v"]]]), np.full((N, N), np.inf)
    north = lambda a: np.flipud(a).copy()                                           # the engine has row 0 north
    total = {30: np.zeros((N, N)), 60: np.zeros((N, N))}
    for seed in range(SEEDS):
        out = _spread(north(lit), -1.0, north(land["elevation"]).astype(float), north(fuel), north(land["density"]).astype(float),
                      north(wet), north(fuel) > 0, wind, cut, seed, 60.0, PARAMS, BASE, CHANCE, CELL, 10, False)
        for minutes in total:
            total[minutes] += np.flipud(out <= minutes)
    keep = (1 - affected) * (fuel > 0) * (lit == np.inf)
    return total[30] / SEEDS * keep, total[60] / SEEDS * keep


def table(scenario, k, burning, affected, new30, new60, burnable):
    return pd.DataFrame({"scenario_id": scenario, "cutoff_step": k, "cell_id": [f"C{i:04d}" for i in range(N * N)],
                         "burning_now": burning.ravel().round(4), "affected_now": affected.ravel().round(4),
                         "new_affected_3": new30.ravel().round(4), "new_affected_6": new60.ravel().round(4),
                         "burnable": burnable.ravel().astype(int)})


def organiser_map(z, land, w, into_app):
    """The organisers' ground and crews for the app: row 0 north, the wind that had arrived at step 18."""
    catalog = pd.read_csv(z.open("scenario_catalog.csv")).set_index("scenario_id")
    resources = pd.read_csv(z.open("core_reference/resources.csv"))
    first = "CAL01" if "CAL01" in catalog.index else catalog.index[0]        # a judge's package may have no CAL01
    at, wx = int(catalog.loc[first, "initial_ignition_cell"][1:]), weather_at(w, first, 18)
    fuel = np.flipud(np.vectorize(FUEL.get)(land["land"]))
    units = [{"id": r.unit_id, "row": N - 1 - int(r.start_cell[1:]) // N, "col": int(r.start_cell[1:]) % N} for r in resources.itertuples()]
    for unit in units:
        if fuel[unit["row"], unit["col"]] == 0:
            unit["row"] = max(unit["row"] - 1, 0)
    labels = {n: "organiser" for n in LAYERS}
    labels.update(value="modelled", road_m="modelled")
    snap = Snapshot(elevation=np.flipud(land["elevation"]), fuel=fuel, density=np.flipud(land["density"]),
                    moisture=np.flipud(land["moisture"]), blocked=np.zeros((N, N), int), value=np.ones((N, N)),
                    wind_time=np.array([0.0]), wind_uv=np.array([[wx["u"], wx["v"]]]),
                    ignition=np.array([[N - 1 - at // N, at % N]]), units=units, labels=labels,
                    about="Organiser wind-shift package (PS1). Land value and road distance are placeholders.")
    for folder in [ROOT / "data" / "organiser", *([ROOT / "data"] if into_app else [])]:
        folder.mkdir(exist_ok=True)
        save(snap, folder / "ps1.npz")


def main(path=PACKAGE, into_app=False):
    began = time.time()
    model, lite = distance_model(), lite_model()
    with zipfile.ZipFile(path) as z:
        land, t, w = terrain(z), thermal(z), weather(z)
        checkpoints = pd.read_csv(z.open("checkpoints.csv"))
        catalog = pd.read_csv(z.open("scenario_catalog.csv")).set_index("scenario_id")
        organiser_map(z, land, w, into_app)
    out, states, took, seen_by = {n: [] for n in CANDIDATES}, [], [], []
    for r in checkpoints.itertuples():
        start = time.perf_counter()
        ignition = int(catalog.loc[r.scenario_id, "initial_ignition_cell"][1:])
        burning, affected, age, sources, duration = estimator()(t, r.scenario_id, r.cutoff_step, ignition, land["burnable"])
        wx = weather_at(w, r.scenario_id, r.cutoff_step)
        zero = np.zeros((N, N))
        before = estimator()(t, r.scenario_id, r.cutoff_step - 6, ignition, land["burnable"])[1]
        made = {"none": (zero, zero), "distance": by_distance(model, burning, affected, land),
                "engine": by_engine(burning, affected, land, wx),
                "trees_lite": by_trees(lite, before, affected, land, wx, r.cutoff_step)}
        for name, (new30, new60) in made.items():
            out[name].append(table(r.scenario_id, r.cutoff_step, burning, affected, new30, new60, land["burnable"]))
        took.append(time.perf_counter() - start)
        seen_by.append(provenance(t, r.scenario_id, r.cutoff_step, age))
        states.append({"scenario_id": r.scenario_id, "cutoff_step": r.cutoff_step, "burn_steps": round(duration, 1),
                       "cells_never_seen": int((age < 0).sum()), "cells_two_or_more_sources": int((sources >= 2).sum()),
                       "expected_affected": round(float(affected.sum())), "expected_burning": round(float(burning.sum())),
                       "wind_to_east_north_ms": [round(wx["u"], 2), round(wx["v"], 2)],
                       **{f"new60_{n}": round(float(made[n][1].sum())) for n in CANDIDATES}})
    MADE.mkdir(parents=True, exist_ok=True)
    files = {}
    for name in CANDIDATES:
        pd.concat(out[name]).to_csv(MADE / f"predictions_{name}.csv", index=False)
        files[name] = sha256((MADE / f"predictions_{name}.csv").read_bytes()).hexdigest()
    (MADE / "predictions.csv").write_bytes((MADE / f"predictions_{primary()}.csv").read_bytes())
    pd.concat(seen_by).to_csv(MADE / "provenance.csv", index=False)
    manifest = {"estimator": estimator().__name__, "package_sha256": sha256(Path(path).read_bytes()).hexdigest(), "primary": primary(), "predictions_sha256": files,
                "truth_read": False, "learned_from_package": False, "rows_each": int(len(checkpoints) * N * N),
                "seconds_per_checkpoint_max": round(max(took), 2), "seconds_total": round(time.time() - began, 1), "states": states}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    given = [a for a in sys.argv[1:] if a != "--app"]
    main(Path(given[0]) if given else PACKAGE, "--app" in sys.argv)
