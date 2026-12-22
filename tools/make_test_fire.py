"""A test fire the Blackout model has never seen, in the organisers' package layout, with its answers kept apart.

The fire is grown by a separate cell model (the wind and slope forms of docs/REPORT.md), not by the learned spread model
it tests, from a random ignition cell with a random wind that shifts once. (The app's own engine was tried first, but its
fires hardly spread on this map: its fuels stop burning at a moisture of 0.30 and most of this map is wetter.) Four sensors read it with their own hit and false-alarm rates,
delays, gaps and faults: one region loses drone coverage for a while and the satellite goes dark. Weather stations
report the wind with noise, mixed units and bad values. Terrain and crews are the organisers'.

    PYTHONPATH=. .venv/bin/python tools/make_test_fire.py [seed]
    -> datasets/processed/test_fires/test_fire_<seed>.zip and test_fire_<seed>_truth.csv
"""
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from fireline import CONFIG  # noqa: E402
from tools import ps1  # noqa: E402

N, LAST, CHECKS, RATE = 64, 72, (18, 30, 42, 54, 66), 0.35
OUT = ROOT / "datasets" / "processed" / "test_fires"
SOURCES = ("DRONE_A", "DRONE_B", "SAT_A", "GROUND_A")


def wind(rng):
    """Per 10-minute step: wind speed (m/s) and the direction it blows from (degrees), with one shift."""
    steps = LAST + 7
    shift = rng.integers(25, 46)
    frm0 = rng.uniform(0, 360)
    frm1 = (frm0 + rng.choice([-1, 1]) * rng.uniform(60, 150)) % 360
    s0, s1 = rng.uniform(3, 9), rng.uniform(4, 11)
    frm = np.where(np.arange(steps) < shift, frm0, frm1) + rng.normal(0, 6, steps)
    speed = np.clip(np.where(np.arange(steps) < shift, s0, s1) + rng.normal(0, 0.6, steps), 0.5, None)
    return speed, frm % 360, int(shift)


def main(seed=7):
    rng = np.random.default_rng(seed)
    with zipfile.ZipFile(ps1.PACKAGE) as z:
        land = ps1.terrain(z)
        copied = {n: z.read(n) for n in ("core_reference/terrain.csv", "core_reference/resources.csv",
                                         "core_reference/weather.csv", "core_reference/historical_transitions.csv",
                                         "sensor_sources.csv")}
    burnable = land["burnable"]
    rows, cols = np.nonzero(burnable[12:52, 12:52])
    while True:                                         # a random start, not the organisers' C2015
        k = rng.integers(len(rows))
        row, col = int(rows[k]) + 12, int(cols[k]) + 12
        if row * N + col != 2015:
            break
    ignition = row * N + col
    speed, frm, shift = wind(rng)
    u, v = -speed * np.sin(np.radians(frm)), -speed * np.cos(np.radians(frm))

    # The truth: a separate cell model with the wind and slope forms of docs/REPORT.md (PROPAGATOR: wind exp(0.1783 w),
    # slope exp(3.533 tan(a)^1.2)), a linear moisture damping and the app's burn times per fuel. It is not the learned
    # logistic model under test. RATE only sets how fast it grows, chosen for a fire of a few hundred hectares in 11 h.
    fuel = np.vectorize(ps1.FUEL.get)(land["land"])
    burn = np.vectorize(lambda f: CONFIG["fuels"][int(f)]["burn_min"])(fuel).astype(float)
    elev, dens, wet = land["elevation"], land["density"], land["moisture"]
    arrival = np.full((N, N), np.inf)
    arrival[row, col] = 0.0
    for e in range(LAST + 6):
        t = e * 10.0
        burning = (arrival <= t) & (t < arrival + burn)
        rate = np.zeros((N, N))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if (dy, dx) == (0, 0):
                    continue
                dist = 100.0 * np.hypot(dy, dx)
                src = np.zeros((N, N), bool)            # src[y, x]: the neighbour at (y - dy, x - dx) is burning
                ys, xs = slice(max(dy, 0), N + min(dy, 0)), slice(max(dx, 0), N + min(dx, 0))
                yd, xd = slice(max(-dy, 0), N + min(-dy, 0)), slice(max(-dx, 0), N + min(-dx, 0))
                src[ys, xs] = burning[yd, xd]
                up = np.zeros((N, N))
                up[ys, xs] = elev[ys, xs] - elev[yd, xd]
                toward = (u[e] * dx + v[e] * dy) / np.hypot(dy, dx)
                slope = np.exp(3.533 * np.clip(up / dist, 0, None) ** 1.2) * np.where(up < 0, 0.7, 1.0)
                rate += src * RATE * dens * np.clip(1 - wet / 0.5, 0, 1) * np.exp(0.1783 * toward) * slope * (100.0 / dist)
        new = (arrival == np.inf) & (fuel > 0) & (rng.random((N, N)) < 1 - np.exp(-rate))
        arrival[new] = t + 10.0
    at = lambda t: arrival <= t                                         # noqa: E731
    on = lambda t: (arrival <= t) & (t < arrival + burn)                # noqa: E731

    # Sensors: their own hit and false-alarm rates, delays, coverage, gaps and faults.
    thermal, pid = [], 0
    rate = {s: (rng.uniform(0.5, 0.8), rng.uniform(0.03, 0.09)) for s in SOURCES}
    stations = rng.choice(N * N, 120, replace=False)
    yy, xx = np.divmod(np.arange(N * N), N)
    for e in range(LAST + 1):
        t = e * 10.0
        lit = at(t).ravel()
        y0, y1 = (yy[lit].min() - 6, yy[lit].max() + 6) if lit.any() else (row - 6, row + 6)
        x0, x1 = (xx[lit].min() - 6, xx[lit].max() + 6) if lit.any() else (col - 6, col + 6)
        near = np.nonzero((yy >= y0) & (yy <= y1) & (xx >= x0) & (xx <= x1))[0]
        looks = {"DRONE_A": rng.choice(near, max(1, len(near) // 4), replace=False),
                 "DRONE_B": rng.choice(near, max(1, len(near) // 4), replace=False),
                 "SAT_A": rng.choice(N * N, 600, replace=False) if e % 3 == 0 and not 40 <= e <= 60 else np.array([], int),
                 "GROUND_A": stations}
        for s in ("DRONE_A", "DRONE_B"):
            if 35 <= e <= 55:                           # blackout: the drones lose the eastern half
                looks[s] = looks[s][xx[looks[s]] < N // 2]
        burning = on(t).ravel()
        for s, cells in looks.items():
            hit, false = rate[s]
            hot = np.where(burning[cells], rng.random(len(cells)) < hit, rng.random(len(cells)) < false)
            value = np.where(hot, rng.uniform(0.7, 1.0, len(cells)), rng.uniform(0.0, 0.55, len(cells)))
            pct = s in ("DRONE_B", "SAT_A") or rng.random() < 0.2
            delay = {"DRONE_A": 1, "DRONE_B": 2, "SAT_A": 6, "GROUND_A": 1}[s]
            span = {"SAT_A": (0.3, 0.7), "GROUND_A": (0.8, 1.0)}.get(s, (0.6, 1.0))
            for c, val in zip(cells, value):
                bad = rng.random() < 0.01
                shown = (-5.0 if bad else val * 100) if pct else (1.7 if bad else val)
                quality = np.nan if rng.random() < 0.03 else round(rng.uniform(*span), 3)
                packet = ["TEST01", f"TEST01-T{pid:06d}", s, f"C{c:04d}", e, e + min(12, int(rng.poisson(delay))),
                          round(float(shown), 3), "pct" if pct else "fraction", quality]
                thermal.append(packet)
                if rng.random() < 0.02:
                    thermal.append(packet)              # a repeated packet
                pid += 1
    weather, wid = [], 0
    spots = rng.integers(0, N * N, 25)
    for e in range(LAST + 1):
        for k, c in enumerate(spots):
            if rng.random() < 0.5:
                continue
            kmh = k % 3 == 0
            sp = max(0.0, float(speed[e]) * (1 + rng.normal(0, 0.15)))
            fr = 400.0 if rng.random() < 0.01 else (float(frm[e]) + rng.normal(0, 15)) % 360    # 400: a bad direction
            weather.append(["TEST01", f"TEST01-W{wid:05d}", f"S{k + 1:02d}", e, e + min(12, int(rng.poisson(2))),
                            100 * int(c % N), 100 * int(c // N), round(sp * 3.6 if kmh else sp, 4), "km/h" if kmh else "m/s",
                            round(fr, 3), round(rng.normal(27, 2), 3), round(float(np.clip(rng.normal(55, 8), 5, 99)), 3)])
            wid += 1

    tables = {
        "scenario_catalog.csv": pd.DataFrame([["TEST01", "test", 0, LAST, f"C{ignition:04d}"]],
                                             columns=["scenario_id", "split", "initial_step", "last_truth_step", "initial_ignition_cell"]),
        "checkpoints.csv": pd.DataFrame([["TEST01", k, 10 * k, 3, 6] for k in CHECKS],
                                        columns=["scenario_id", "cutoff_step", "cutoff_minute", "forecast_horizon_steps_1", "forecast_horizon_steps_2"]),
        "thermal_packets.csv": pd.DataFrame(thermal, columns=["scenario_id", "packet_id", "source_id", "cell_id", "event_step",
                                                              "available_step", "thermal_value", "thermal_unit", "quality_hint"]),
        "weather_packets.csv": pd.DataFrame(weather, columns=["scenario_id", "packet_id", "station_id", "event_step", "available_step",
                                                              "x_m", "y_m", "wind_speed", "speed_unit", "wind_from_deg", "temp_c", "humidity_pct"])}
    truth = []
    for k in CHECKS:
        t = 10.0 * k
        truth.append(pd.DataFrame({"scenario_id": "TEST01", "cutoff_step": k, "cell_id": [f"C{c:04d}" for c in range(N * N)],
                                   "burning_now": on(t).ravel().astype(int), "affected_now": at(t).ravel().astype(int),
                                   "new_affected_3": (~at(t) & at(t + 30)).ravel().astype(int),
                                   "new_affected_6": (~at(t) & at(t + 60)).ravel().astype(int),
                                   "burnable": burnable.ravel().astype(int)}))
    OUT.mkdir(parents=True, exist_ok=True)
    package = OUT / f"test_fire_{seed}.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in copied.items():
            z.writestr(name, data)
        for name, table in tables.items():
            buffer = io.StringIO()
            table.to_csv(buffer, index=False)
            z.writestr(name, buffer.getvalue())
    pd.concat(truth).to_csv(OUT / f"test_fire_{seed}_truth.csv", index=False)
    about = {"package": str(package.relative_to(ROOT)), "ignition": f"C{ignition:04d}", "wind_shift_step": shift,
             "wind_before_ms_from": [round(float(speed[0]), 1), round(float(frm[0]))],
             "wind_after_ms_from": [round(float(speed[-1]), 1), round(float(frm[-1]))],
             "sensor_hit_and_false_alarm": {s: [round(a, 2), round(b, 3)] for s, (a, b) in rate.items()},
             "thermal_packets": len(thermal), "weather_packets": len(weather),
             "burned_cells_at": {f"{k * 10 // 60} h": int(at(10.0 * k).sum()) for k in CHECKS}}
    (OUT / f"test_fire_{seed}.json").write_text(json.dumps(about, indent=1))
    print(json.dumps(about))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
