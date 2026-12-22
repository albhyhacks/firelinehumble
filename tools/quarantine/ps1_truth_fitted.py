# QUARANTINED, 21 Dec 2026. This learns the state estimate and a recalibration from calibration_truth.csv, which the owner's
# rules do not allow. Its predictions must not be submitted. Kept as the record of docs/tracks/PROTOCOL_PS1.md.
raise SystemExit("quarantined: fitted on organiser truth; use tools/ps1.py")
"""The organisers' wind-shift package: cleaned arrivals to forecasts, and the map for the app (docs/tracks/PROTOCOL_PS1.md).

    PYTHONPATH=. python tools/ps1.py [package.zip] [--app]      app environment, offline

Writes datasets/processed/ps1/predictions.csv, data/organiser/ps1.npz (research mode lists it) and
docs/tracks/evidence/PS1/results.json. With --app the map also goes to data/, where the simulator lists it.
"""
import json
import sys
import zipfile
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import maximum_filter, uniform_filter
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

from fireline import CONFIG
from fireline.snapshot import LAYERS, Snapshot, save

ROOT = Path(__file__).parent.parent
PACKAGE = ROOT / "PS1_THE_BLACKOUT_Wind_Shift_Datasets.zip"
OUT = ROOT / "docs" / "tracks" / "evidence" / "PS1"
MADE = ROOT / "datasets" / "processed" / "ps1"
N, CELL = 64, 100.0
FUEL = {"forest": 3, "grass": 1, "shrub": 2, "rock": 0}          # our classes; "forest" taken as dry forest
TARGETS = ["burning_now", "affected_now", "new_affected_3", "new_affected_6"]


def speed_ms(value, unit):
    v = np.where(unit == "km/h", value / 3.6, value)
    return np.where((value >= 0) & (v <= 60), v, np.nan)


def terrain(z):
    t = pd.read_csv(z.open("core_reference/terrain.csv")).drop_duplicates("cell_id").sort_values("cell_id")
    assert len(t) == N * N, "terrain does not cover the grid"
    t = t.replace(-999.0, np.nan)
    t["elevation"] = np.where(t["elevation_unit"] == "ft", t["elevation"] * 0.3048, t["elevation"])
    for c in ("fuel_density", "fuel_moisture"):
        t.loc[(t[c] < 0) | (t[c] > 1), c] = np.nan
        t[c] = t[c].fillna(t.groupby("land_cover")[c].transform("median"))
    index = t["cell_id"].str[1:].astype(int)
    assert (index == np.arange(N * N)).all() and (t["x_m"] == CELL * (index % N)).all() and (t["y_m"] == CELL * (index // N)).all()
    grid = lambda c: t[c].to_numpy().reshape(N, N)        # [y, x]
    return {"elevation": grid("elevation"), "density": grid("fuel_density"), "moisture": grid("fuel_moisture"),
            "land": grid("land_cover"), "burnable": grid("land_cover") != "rock"}


def thermal(z):
    d = pd.read_csv(z.open("thermal_packets.csv")).drop_duplicates(["scenario_id", "packet_id"])
    top = np.where(d["thermal_unit"] == "pct", 100.0, 1.0)
    ok = d["thermal_value"].between(0, top)
    d = d[ok].assign(value=(d["thermal_value"] / top)[ok], cell=d["cell_id"][ok].str[1:].astype(int))
    return d[["scenario_id", "cell", "event_step", "available_step", "value", "quality_hint"]]


def weather(z):
    w = pd.read_csv(z.open("weather_packets.csv")).drop_duplicates(["scenario_id", "packet_id"])
    w["speed"] = speed_ms(w["wind_speed"], w["speed_unit"])
    w.loc[~w["wind_from_deg"].between(0, 360), "wind_from_deg"] = np.nan
    a = np.radians(w["wind_from_deg"])
    w["u"], w["v"] = -w["speed"] * np.sin(a), -w["speed"] * np.cos(a)        # towards east, towards north
    return w.dropna(subset=["u", "v"])


def wind_at(w, scenario, k):
    """Mean wind of the six newest event steps that had arrived by step k."""
    known = w[(w["scenario_id"] == scenario) & (w["available_step"] <= k)]
    recent = known[known["event_step"] > known["event_step"].max() - 6]
    return float(recent["u"].mean()), float(recent["v"].mean())


def cell_features(t, scenario, k, ignition):
    """One row per cell from the thermal readings that had arrived by step k."""
    d = t[(t["scenario_id"] == scenario) & (t["available_step"] <= k)].sort_values(["event_step", "available_step"])
    latest, age, quality, peak, seen = np.zeros(N * N), np.full(N * N, 72.0), np.zeros(N * N), np.zeros(N * N), np.zeros(N * N)
    last = d.groupby("cell").tail(1)
    latest[last["cell"]], age[last["cell"]], quality[last["cell"]], seen[last["cell"]] = last["value"], k - last["event_step"], last["quality_hint"], 1
    recent = d[d["event_step"] > k - 12].groupby("cell")["value"].max()
    peak[recent.index] = recent
    ever = np.zeros(N * N)
    most = d.groupby("cell")["value"].max()
    ever[most.index] = most
    grid = lambda a: a.reshape(N, N)
    y, x = np.divmod(np.arange(N * N), N)
    far = np.hypot(y - ignition // N, x - ignition % N)
    columns = [latest, seen, age / 72, quality, peak, ever, maximum_filter(grid(peak), 3).ravel(), uniform_filter(grid(ever), 5).ravel(),
               uniform_filter(grid(ever), 11).ravel(), far / 64, np.full(N * N, k / 72), far / 64 * k / 72]
    return np.stack(columns, axis=1)


def transition_model(z):
    h = pd.read_csv(z.open("core_reference/historical_transitions.csv"))
    h["moisture"] = h["moisture"].fillna(h["moisture"].median())
    columns = ["fuel_density", "moisture", "slope_deg", "wind_toward_target_ms", "distance_m"]
    return LogisticRegression(C=1.0, max_iter=2000).fit(h[columns].to_numpy(), h["ignited_next_step"]), float(h["ignited_next_step"].mean())


def chances_between(model, land, wind, north):
    """For each of 8 directions, the chance that a burning neighbour lights each cell in one step. north: sign of y."""
    u, v = wind
    out = []
    for dy, dx in [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]:    # from the source to the target
        dist = CELL * np.hypot(dy, dx)
        source = np.roll(land["elevation"], (dy, dx), (0, 1))
        slope = np.degrees(np.arctan((land["elevation"] - source) / dist))
        along = (u * dx + v * dy * north) / np.hypot(dy, dx)
        x = np.stack([land["density"], land["moisture"], np.clip(slope, -30, 30), np.full((N, N), np.clip(along, -12, 12)),
                      np.full((N, N), dist)], axis=-1).reshape(N * N, 5)
        out.append(((dy, dx), model.predict_proba(x)[:, 1].reshape(N, N)))
    return out


def shifted(a, dy, dx):
    out = np.roll(a, (dy, dx), (0, 1))
    if dy:
        out[0 if dy > 0 else -1] = 0
    if dx:
        out[:, 0 if dx > 0 else -1] = 0
    return out


def spread(burning, affected, steps, burnable):
    """New-affected chances after 3 and 6 steps, cells treated as independent."""
    q, a, out = burning.copy(), affected.copy(), {}
    for k in range(1, 7):
        miss = np.ones((N, N))
        for (dy, dx), p in steps:
            miss *= 1 - shifted(q, dy, dx) * p
        new = (1 - a) * (1 - miss) * burnable
        a, q = a + new, np.minimum(q + new, 1)
        if k in (3, 6):
            out[k] = a - affected
    return out


def level(p, y):
    """Two numbers that move chances to the calibration's level (protocol addendum). Returns a function."""
    z = lambda v: np.log(np.clip(v, 1e-6, 1 - 1e-6) / (1 - np.clip(v, 1e-6, 1 - 1e-6))).reshape(-1, 1)
    model = LogisticRegression(C=1e6, max_iter=5000).fit(z(p), y)
    return lambda v: model.predict_proba(z(v))[:, 1]


def score(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    said, true = p >= 0.5, y == 1
    zero = float(np.mean(y))         # Brier of saying nothing happens
    return {"brier": round(float(np.mean((p - y) ** 2)), 5), "skill_over_nothing": round(float(1 - np.mean((p - y) ** 2) / zero), 3),
            "average_precision": round(float(average_precision_score(y, p)), 3) if 0 < y.sum() else None,
            "iou_at_half": round(float((said & true).sum() / max((said | true).sum(), 1)), 3),
            "expected_cells": round(float(p.sum()), 1), "true_cells": int(y.sum())}


def main(path=PACKAGE, into_app=False):
    with zipfile.ZipFile(path) as z:
        land, t, w = terrain(z), thermal(z), weather(z)
        model, rate = transition_model(z)
        checkpoints = pd.read_csv(z.open("checkpoints.csv"))
        catalog = pd.read_csv(z.open("scenario_catalog.csv")).set_index("scenario_id")
        truth = pd.read_csv(z.open("calibration_truth.csv"))
        resources = pd.read_csv(z.open("core_reference/resources.csv"))
    burnable = land["burnable"]
    ignition = {s: int(c[1:]) for s, c in catalog["initial_ignition_cell"].items()}
    features = {(r.scenario_id, r.cutoff_step): cell_features(t, r.scenario_id, r.cutoff_step, ignition[r.scenario_id])
                for r in checkpoints.itertuples()}
    truth = {(s, k): g.sort_values("cell_id") for (s, k), g in truth.groupby(["scenario_id", "cutoff_step"])}
    assert all((g["burnable"].to_numpy() == burnable.ravel()).all() for g in truth.values()), "burnable differs from the truth file"

    def state_model(keys, target):
        x = np.concatenate([features[key][burnable.ravel()] for key in keys])
        y = np.concatenate([truth[key][target].to_numpy()[burnable.ravel()] for key in keys])
        return LogisticRegression(C=1.0, max_iter=5000).fit(x, y)

    def forecast(key, training, north=1):
        state = {n: np.where(burnable.ravel(), state_model(training, n).predict_proba(features[key])[:, 1], 0) for n in TARGETS[:2]}
        burning, affected = state["burning_now"], np.maximum(state["affected_now"], state["burning_now"])
        wind = wind_at(w, key[0], key[1])
        steps = chances_between(model, land, wind, north)
        flat = [(d, np.full((N, N), rate)) for d, _ in steps]
        b, a = burning.reshape(N, N), affected.reshape(N, N)
        return burning, affected, spread(b, a, steps, burnable), spread(b, a, flat, burnable), wind

    calibration = sorted(truth)
    rows = {n: [] for n in ("y_burning", "y_affected", "burning", "affected", "y3", "y6", "model3", "model6", "flat3", "flat6", "south3", "south6")}
    each = []
    for key in calibration:
        others = [k for k in calibration if k != key]
        burning, affected, made, flat, wind = forecast(key, others)
        south = forecast(key, others, north=-1)[2]
        y = truth[key]
        keep = burnable.ravel()
        for name, v in (("y_burning", y["burning_now"].to_numpy()), ("y_affected", y["affected_now"].to_numpy()), ("burning", burning),
                        ("affected", affected), ("y3", y["new_affected_3"].to_numpy()), ("y6", y["new_affected_6"].to_numpy())):
            rows[name].append(v[keep])
        for h in (3, 6):
            rows[f"model{h}"].append(made[h].ravel()[keep])
            rows[f"flat{h}"].append(flat[h].ravel()[keep])
            rows[f"south{h}"].append(south[h].ravel()[keep])
        each.append({"cutoff_step": key[1], "wind_towards_east_north_ms": [round(v, 2) for v in wind],
                     "true_new_6": int(y["new_affected_6"].sum()), "expected_new_6": round(float(made[6].sum()), 1)})
    every = {n: np.concatenate(v) for n, v in rows.items()}
    result = {"package_sha256": sha256(Path(path).read_bytes()).hexdigest(), "scored": "CAL01, five checkpoints, one left out in turn",
              "burning_now": score(every["y_burning"], every["burning"]), "affected_now": score(every["y_affected"], every["affected"])}
    for h in (3, 6):
        y = every[f"y{h}"]
        result[f"new_affected_{h}"] = {"model": score(y, every[f"model{h}"]), "fixed_chance": score(y, every[f"flat{h}"]),
                                       "no_new_spread": score(y, np.zeros_like(y)), "model_with_y_south": score(y, every[f"south{h}"])}
    result["by_checkpoint"] = each

    keep = burnable.ravel()
    for h in (3, 6):        # post-hoc: see the protocol addendum
        y, p = rows[f"y{h}"], rows[f"model{h}"]
        left_out = [level(np.concatenate(p[:i] + p[i + 1:]), np.concatenate(y[:i] + y[i + 1:]))(p[i]) for i in range(len(y))]
        result[f"new_affected_{h}"]["levelled_post_hoc"] = score(every[f"y{h}"], np.concatenate(left_out))

    def fix(key, h, chance):
        use = [i for i, k in enumerate(calibration) if k != key]
        f = level(np.concatenate([rows[f"model{h}"][i] for i in use]), np.concatenate([rows[f"y{h}"][i] for i in use]))
        return np.where(keep, f(chance), 0.0)

    out, raw = [], []
    cells = [f"C{k:04d}" for k in range(N * N)]
    for r in checkpoints.itertuples():
        key = (r.scenario_id, r.cutoff_step)
        training = [k for k in calibration if k != key]          # CAL01 checkpoints are left out of their own fit
        burning, affected, made, _, _ = forecast(key, training)
        out.append(pd.DataFrame({"scenario_id": key[0], "cutoff_step": key[1], "cell_id": cells, "burning_now": burning.round(4),
                                 "affected_now": affected.round(4), "new_affected_3": fix(key, 3, made[3].ravel()).round(4),
                                 "new_affected_6": fix(key, 6, made[6].ravel()).round(4), "burnable": burnable.ravel().astype(int)}))
        raw.append(out[-1].assign(new_affected_3=made[3].ravel().round(4), new_affected_6=made[6].ravel().round(4)))
    MADE.mkdir(parents=True, exist_ok=True)
    predictions = pd.concat(out)
    predictions.to_csv(MADE / "predictions.csv", index=False)
    pd.concat(raw).to_csv(MADE / "predictions_uncorrected.csv", index=False)
    result["predictions_rows"] = len(predictions)

    # The same map for the app: row 0 north. The organisers' ground and crews, the wind that had arrived at step 18.
    north = lambda a: np.flipud(a)
    u, v = wind_at(w, "CAL01", 18)
    units = [{"id": r.unit_id, "row": N - 1 - int(r.start_cell[1:]) // N, "col": int(r.start_cell[1:]) % N} for r in resources.itertuples()]
    fuel = north(np.vectorize(FUEL.get)(land["land"]))
    for unit in units:
        if fuel[unit["row"], unit["col"]] == 0:
            unit["row"] = max(unit["row"] - 1, 0)
    labels = {n: "organiser" for n in LAYERS}
    labels.update(value="modelled", road_m="modelled")
    at = ignition["CAL01"]
    snap = Snapshot(elevation=north(land["elevation"]), fuel=fuel, density=north(land["density"]), moisture=north(land["moisture"]),
                    blocked=np.zeros((N, N), int), value=np.ones((N, N)), wind_time=np.array([0.0]), wind_uv=np.array([[u, v]]),
                    ignition=np.array([[N - 1 - at // N, at % N]]), units=units, labels=labels,
                    about="Organiser wind-shift package (PS1). Land value and road distance are placeholders; y taken as north.")
    for folder in [ROOT / "data" / "organiser", *([ROOT / "data"] if into_app else [])]:
        folder.mkdir(exist_ok=True)
        save(snap, folder / "ps1.npz")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    given = [a for a in sys.argv[1:] if a != "--app"]
    main(Path(given[0]) if given else PACKAGE, "--app" in sys.argv)
