"""The forecasting task of docs/tracks/PROTOCOL_P3.md: fires, issue times, what is known then, and the truth.

candidates() and features() use only what is known at the issue time. outcome() reads the future and is for scoring only.
"""
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt, uniform_filter

from fireline.ai import air
from tools.get_real_fires import fuel_of

ROOT = Path(__file__).parent.parent
DATA = ROOT / "datasets" / "processed" / "ptfs"
HOLDOUT = ROOT / "docs" / "tracks" / "holdout.json"
CELL, LONGEST_H, REACH_M, REACH_M_PER_H, FURTHEST_M = 100, 24.0, 500.0, 3000.0, 10_000.0
HORIZONS_H, UNKNOWN_PAST_END = (1.0, 3.0, 6.0, 12.0), 0.05
FEATURES = ["log_d", "log_d_front", "cos_wind", "side_wind", "cos_front", "wind", "gust", "temp", "humidity", "dead_moisture",
            "days_since_rain", "rain_30d", "hour_sin", "hour_cos", "log_h", "slope", "rise", "fuel", "density",
            "path_burnable", "path_cover", "open_share", "burned_500m", "burned_2km", "upwind_300m", "upwind_600m",
            "upwind_1200m", "upwind_2400m", "log_area", "log_speed", "log_growth", "age_h", "since_burned_h", "log_need",
            # added for A7b; the first BASIC columns are the A7 model's
            "cos_growth", "log_upwind_distance", "path_climb", "path_top", "fosberg", "wind_along", "gust_along",
            "fresh_share", "front_ratio"]
BASIC = FEATURES.index("cos_growth")


def names(sealed=False):
    """Development fires, or the sealed ones. Sealed fires are asked for only by the one final scoring."""
    kept = json.loads(HOLDOUT.read_text())["sealed" if sealed else "development"]
    return [n for n in kept if (DATA / f"{n}.npz").exists()]


def load(name):
    with np.load(DATA / f"{name}.npz") as z:
        fire = {k: z[k] for k in z.files if k != "info"}
        fire.update(json.loads(str(z["info"])))
    codes = fire.pop("landcover")
    table = {int(c): fuel_of(str(int(c))) if c else (0, 0.0) for c in np.unique(codes)}
    fire["fuel"] = np.zeros(codes.shape, np.int64)
    fire["density"] = np.zeros(codes.shape)
    for code, (fuel, density) in table.items():
        fire["fuel"][codes == code], fire["density"][codes == code] = fuel, density
    return fire


def intervals(fire):
    """(i, h): forecasts issued at times[i] for times[i + 1], h hours later."""
    t = fire["times"]
    return [(i, (t[i + 1] - t[i]) / 60) for i in range(len(t) - 1) if (t[i + 1] - t[i]) / 60 <= LONGEST_H]


def exact(fire, until):
    """Whether the maps say what had burned by `until` for every cell. Reads the future: it picks evaluation cases."""
    late = np.isfinite(fire["arrival"]) & (fire["arrival"] > until)
    after = fire["after"][late]
    return not (np.isnan(after) | (after < until)).any()


def forecast_cases(fire):
    """(i, h) of benchmark F: every map time and fixed horizon whose truth is known, growth or not."""
    arrival, t = fire["arrival"], fire["times"]
    unknown = np.isnan(arrival).sum()
    complete = unknown <= UNKNOWN_PAST_END * (unknown + np.isfinite(arrival).sum())
    return [(i, h) for i in range(len(t)) for h in HORIZONS_H
            if exact(fire, t[i] + 60 * h) and (t[i] + 60 * h <= t[-1] or complete)]


def weather(fire, t, t_next=None):
    """Wind (towards east, towards north, m/s) and air. With `t_next` the mean over the interval: ERA5 after issue."""
    at = fire["wx_min"]
    now = int(np.searchsorted(at, t, side="right") - 1)
    window = slice(now, now + 1) if t_next is None else slice(now, int(np.searchsorted(at, t_next, side="right")))
    speed, towards = fire["wx_wind_speed_10m"][window], np.radians(fire["wx_wind_direction_10m"][window])
    rain = fire["wx_precipitation"][: now + 1]
    wet = np.flatnonzero(rain >= 0.5)
    return {"u": float(np.mean(-speed * np.sin(towards))), "v": float(np.mean(-speed * np.cos(towards))),
            "gust": float(np.mean(fire["wx_wind_gusts_10m"][window])), "temp": float(np.mean(fire["wx_temperature_2m"][window])),
            "humidity": float(np.mean(fire["wx_relative_humidity_2m"][window])),
            "days_since_rain": float((at[now] - at[wet[-1]]) / 1440) if len(wet) else float((at[now] - at[0]) / 1440),
            "rain_30d": float(rain[max(0, now - 720): now + 1].sum())}


def state(fire, i):
    """What is known at times[i]. Nothing that burned later is read."""
    t = fire["times"][i]
    arrival = fire["arrival"]
    seen = np.where(np.nan_to_num(arrival, nan=np.inf) <= t, arrival, np.inf)
    burned = np.isfinite(seen)
    before = seen <= fire["times"][i - 1] if i else None
    speed = growth = np.nan
    if i and before.any():
        hours = (t - fire["times"][i - 1]) / 60
        fresh = burned & ~before
        if fresh.any():
            speed = float(np.percentile(distance_transform_edt(~before)[fresh], 90) * CELL / hours)
            growth = float((np.sqrt(burned.sum() / np.pi) - np.sqrt(before.sum() / np.pi)) * CELL / hours)
    front = burned & ~before if i and (burned & ~before).any() else burned
    return {"t": t, "seen": seen, "burned": burned, "front": front, "speed": speed, "growth": growth}


def candidates(fire, known, h):
    """The cells a forecast is made for, and the distance and nearest burned cell of every cell. Issue time only."""
    far, near = distance_transform_edt(~known["burned"], return_indices=True)
    reach = min(REACH_M + REACH_M_PER_H * h, FURTHEST_M)
    return (far * CELL <= reach) & ~known["burned"] & (fire["fuel"] > 0), far * CELL, near


def outcome(fire, until, cells, burned):
    """For scoring: which candidates can be judged (burn time not unknown), whether each of those had burned by `until`,
    and how many newly burned cells lay outside the candidates."""
    after = np.nan_to_num(fire["arrival"], nan=np.inf) <= until
    unknown = np.isnan(fire["arrival"])
    judged = ~unknown[cells]
    return judged, after[cells][judged], int((after & ~burned & ~cells & ~unknown).sum())


def features(fire, h, cells, far, near, known, wx):
    """One row per cell of `cells`, columns FEATURES. `wx` comes from weather()."""
    r, c = np.nonzero(cells)
    nr, nc = near[0][r, c], near[1][r, c]
    ffar, fnear = distance_transform_edt(~known["front"], return_indices=True)
    d, df = far[r, c], ffar[r, c] * CELL
    wind = float(np.hypot(wx["u"], wx["v"]))
    east, north = (wx["u"] / wind, wx["v"] / wind) if wind > 1e-6 else (0.0, 0.0)

    def bearing(sr, sc):
        x, y = (c - sc).astype(float), (sr - r).astype(float)
        length = np.maximum(np.hypot(x, y), 1e-9)
        return (x * east + y * north) / length, np.abs(x * north - y * east) / length

    cos_w, side_w = bearing(nr, nc)
    cos_f, _ = bearing(fnear[0][r, c], fnear[1][r, c])
    rise = fire["elevation"][r, c] - fire["elevation"][nr, nc]
    open_ground = (fire["fuel"] > 0).astype(float)
    on = np.linspace(0, 1, 7)[1:-1]
    pr = np.rint(nr[:, None] + on * (r - nr)[:, None]).astype(int)
    pc = np.rint(nc[:, None] + on * (c - nc)[:, None]).astype(int)
    burned = known["burned"].astype(float)
    rows, cols = burned.shape
    upwind = []
    for k in (3, 6, 12, 24):   # is it burned this far against the wind: the fire that would be blown here
        sr, sc = np.rint(r + k * north).astype(int), np.rint(c - k * east).astype(int)
        inside = (sr >= 0) & (sr < rows) & (sc >= 0) & (sc < cols)
        hit = np.zeros(len(r))
        hit[inside] = burned[sr[inside], sc[inside]]
        upwind.append(hit)
    moisture = air(wx["temp"], wx["humidity"], fire["weather_height_m"], float(fire["elevation"][known["burned"]].mean()))[2]
    hour = (int(fire["t0"][11:13]) + (int(fire["t0"][14:16]) + known["t"]) / 60) % 24
    n = len(r)
    same = lambda v: np.full(n, v, float)
    age_of_nearest = (known["t"] - known["seen"][nr, nc]) / 60
    speed = known["speed"]
    columns = [np.log(d), np.log(np.maximum(df, CELL)), cos_w, side_w, cos_f, same(wind), same(wx["gust"]), same(wx["temp"]),
               same(wx["humidity"]), same(float(moisture)), same(wx["days_since_rain"]), same(wx["rain_30d"]),
               same(np.sin(2 * np.pi * hour / 24)), same(np.cos(2 * np.pi * hour / 24)), same(np.log(h)), rise / d, rise,
               fire["fuel"][r, c], fire["density"][r, c], open_ground[pr, pc].mean(axis=1), fire["density"][pr, pc].mean(axis=1),
               uniform_filter(open_ground, 5, mode="nearest")[r, c], uniform_filter(burned, 11, mode="nearest")[r, c],
               uniform_filter(burned, 41, mode="constant")[r, c], *upwind,
               same(np.log(burned.sum())), same(np.log(max(speed, 1.0)) if np.isfinite(speed) else np.nan),
               same(np.log(max(known["growth"], 1.0)) if np.isfinite(known["growth"]) else np.nan),
               same(known["t"] / 60), age_of_nearest, np.log(d) - np.log(h) - (np.log(max(speed, 1.0)) if np.isfinite(speed) else np.nan)]
    # Which way the fire last grew: from the middle of what had burned before to the middle of what is new.
    fresh = known["front"]
    old = known["burned"] & ~fresh
    cos_growth = same(np.nan)
    if old.any():
        (fy, fx), (oy, ox) = (np.argwhere(m).mean(axis=0) for m in (fresh, old))
        gx, gy = fx - ox, oy - fy
        x_, y_ = (c - nc).astype(float), (nr - r).astype(float)
        cos_growth = (x_ * gx + y_ * gy) / np.maximum(np.hypot(x_, y_) * np.hypot(gx, gy), 1e-9)
    # How far against the wind the nearest burned cell is: what a wind-driven front would have to cross.
    upwind_far = np.full(n, np.nan)
    for k in range(60, 0, -1):
        sr, sc = np.rint(r + k * north).astype(int), np.rint(c - k * east).astype(int)
        inside = (sr >= 0) & (sr < rows) & (sc >= 0) & (sc < cols)
        hit = np.zeros(n, bool)
        hit[inside] = known["burned"][sr[inside], sc[inside]]
        upwind_far[hit] = k
    path_height = np.column_stack([fire["elevation"][nr, nc], fire["elevation"][pr, pc], fire["elevation"][r, c]])
    climb = np.maximum(np.diff(path_height, axis=1), 0).sum(axis=1) / d
    top = path_height.max(axis=1) - path_height[:, -1]
    damp = np.clip(float(moisture) / 0.30, 0, 1)
    fosberg = (1 - 2 * damp + 1.5 * damp**2 - 0.5 * damp**3) * np.sqrt(1 + (wind * 2.237) ** 2) / 0.3002
    columns += [cos_growth, np.log(upwind_far * CELL), climb, top, same(fosberg), wind * cos_w, wx["gust"] * cos_w,
                same(fresh.sum() / known["burned"].sum()), np.log(np.maximum(df, CELL) / d)]
    return np.stack(columns, axis=1).astype(np.float32)
