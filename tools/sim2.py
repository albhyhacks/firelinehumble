"""SIM2: simulated fires and fallible sensors for judging fire-state estimators. Independent of v4 and v5 code.

A stochastic cellular automaton (each burning cell lights neighbours by chance; embers carry fire downwind), unlike the
travel-time fire of synthetic_fires.py. Not real fires: results on it are not real-world accuracy.
Grid [row, col] with row = y north, as the organiser inputs and tools/ps1.py. A step is 10 minutes.
"""
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter, uniform_filter

N, LAST, SUB = 64, 78, 2
SPEED = 0.45                                     # overall spread vigour (set so fires fill about a third of the map by the last checkpoint)
# Conditions: "base" is what v5 met (seeds 0-29, 1000-1029, 3000-3011). "X" (v5.1 protocol) changes the world: faster fires, more
# barriers, smaller fuel patches, up to three ignitions, more embers and long jumps, stronger winds, noisier and weaker sensors,
# longer delays and more blackouts. Same code paths otherwise; the base random stream is untouched.
COND = {"base": dict(speed=SPEED, patch=5, barriers=(0, 3), second=0.3, third=0.0, ember=0.0025, jump=0.06, wind=(2.5, 8), noise=1.0, gain=(0.7, 1.15),
                     delay=1.0, blackouts=3),
        "X": dict(speed=0.42, patch=3, barriers=(1, 5), second=0.5, third=0.25, ember=0.004, jump=0.10, wind=(3.5, 11), noise=1.5, gain=(0.5, 1.15),
                  delay=1.5, blackouts=4)}
OFFSETS = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
LIGHT = np.array([0.0, 0.30, 0.20, 0.11])        # per sub-step chance from one burning neighbour: none, grass, shrub, forest
DURATION = np.array([0, 3.0, 7.0, 16.0])         # steps a cell burns on average
INTENSITY = np.array([0, 0.75, 0.9, 1.0])


def smooth(r, sigma):
    a = gaussian_filter(r.normal(0, 1, (N, N)), sigma)
    return (a - a.mean()) / a.std()


def landscape(r, c):
    patch = smooth(r, c["patch"])
    fuel = np.digitize(patch + 0.3 * smooth(r, 2), [-0.5, 0.6]) + 1          # grass, shrub, forest
    elevation = 160 * smooth(r, 8)
    barrier = np.zeros((N, N), bool)
    for _ in range(r.integers(*c["barriers"])):                                          # rivers and roads, with gaps
        line = r.integers(6, 58)
        strip = np.zeros((N, N), bool)
        strip[line:line + r.integers(1, 3)] = True
        strip[:, r.integers(0, 56):][:, :r.integers(2, 8)] = False
        barrier |= strip if r.random() < 0.5 else strip.T
    lake = smooth(r, 4) > 2.0
    barrier |= lake
    fuel = np.where(barrier, 0, fuel)
    return fuel, elevation, barrier


def weather(r, c):
    """Wind towards (u, v) in m/s for each step, with gradual shifts, and a day-cycle fuel dryness."""
    t = np.arange(LAST + 1)
    speed = np.clip(r.uniform(*c["wind"]) + 1.5 * np.sin(t / r.uniform(8, 20) + r.uniform(0, 6)) + np.cumsum(r.normal(0, 0.15, len(t))), 0.8, 14)
    angle = np.full(len(t), r.uniform(0, 2 * np.pi))
    for when in np.sort(r.integers(15, 66, r.integers(0, 3))):
        angle[when:] += r.choice([-1, 1]) * r.uniform(1.0, 2.6) * np.clip((t[when:] - when) / r.integers(4, 12), 0, 1)
    dry = 1 + 0.35 * np.sin(2 * np.pi * (t + r.integers(0, 144)) / 144)
    return speed * np.cos(angle), speed * np.sin(angle), dry


def burn(r, fuel, elevation, barrier, u, v, dry, c):
    """First burning step, last burning step, and the origins ([(step, row, col)])."""
    height = np.full((N, N), np.inf)
    ends = np.full((N, N), np.inf)
    duration = DURATION[fuel] * np.exp(r.normal(0, 0.3, (N, N)))
    y0, x0 = r.integers(14, 50, 2)
    while fuel[y0, x0] == 0:
        y0, x0 = r.integers(14, 50, 2)
    origins = [(0, int(y0), int(x0))]
    for chance in (c["second"], c["third"]):
        if chance and r.random() < chance:
            origins.append((int(r.integers(8, 40)), int(r.integers(4, 60)), int(r.integers(4, 60))))
    gain = r.uniform(0.07, 0.17)                                               # wind response per m/s
    rise = np.gradient(elevation)                                              # metres per cell: (d/drow, d/dcol)
    for step in range(LAST + 1):
        for when, y, x in origins:
            if when == step and fuel[y, x] and not np.isfinite(height[y, x]):
                height[y, x], ends[y, x] = step, step + duration[y, x]
        for sub in range(SUB):
            now = step + sub / SUB
            fire = (height <= now) & (ends > now)
            if not fire.any():
                continue
            miss = np.ones((N, N))
            for dy, dx in OFFSETS:
                d = np.hypot(dy, dx)
                along = (u[step] * dx + v[step] * dy) / d
                climb = (rise[0] * dy + rise[1] * dx) / (100 * d)
                chance = LIGHT[fuel] * np.exp(gain * along + 3.0 * climb) * dry[step] / d / SUB * c["speed"]
                source = np.roll(fire, (dy, dx), (0, 1))
                miss *= np.where(source, 1 - np.clip(chance, 0, 0.9), 1)
            light = (r.random((N, N)) > miss) & ~np.isfinite(height) & (fuel > 0)
            ys, xs = np.nonzero(fire)                                          # embers
            if len(ys):
                speed, angle = np.hypot(u[step], v[step]), np.arctan2(v[step], u[step])
                count = r.poisson(len(ys) * c["ember"] * speed * (fuel[ys, xs] >= 2).mean())
                pick = r.integers(0, len(ys), count)
                far = r.exponential(2.0 + 0.6 * speed, count) + np.where(r.random(count) < c["jump"], r.uniform(8, 18, count), 0)
                a = angle + r.normal(0, 0.35, count)
                ty, tx = np.rint(ys[pick] + far * np.sin(a)).astype(int), np.rint(xs[pick] + far * np.cos(a)).astype(int)
                ok = (ty >= 0) & (ty < N) & (tx >= 0) & (tx < N)
                ty, tx = ty[ok], tx[ok]
                light[ty, tx] |= (r.random(len(ty)) < 0.3) & (fuel[ty, tx] > 0) & ~np.isfinite(height[ty, tx])
            height[light] = now
            ends[light] = now + duration[light]
    return height, ends, origins


def make(seed, cond="base"):
    c = COND[cond]
    r = np.random.default_rng(seed)
    fuel, elevation, barrier = landscape(r, c)
    u, v, dry = weather(r, c)
    arrival, end, origins = burn(r, fuel, elevation, barrier, u, v, dry, c)
    fire = {"seed": seed, "fuel": fuel, "elevation": elevation, "barrier": barrier, "burnable": fuel > 0, "arrival": arrival,
            "end": end, "origins": origins, "ignition": int(origins[0][1] * N + origins[0][2]), "wind_u": u, "wind_v": v}
    fire.update(sensors(r, fire, c))
    return fire


def intensity(fire, step):
    """What a perfect thermal sensor would read in each cell at `step`."""
    a, e, fuel = fire["arrival"], fire["end"], fire["fuel"]
    burning = (a <= step) & (e > step)
    after = (e <= step)
    cooling = np.where(after, 0.35 * np.exp(-np.clip(step - np.where(np.isfinite(e), e, 1e9), 0, 60) / 4.0), 0.0)
    return np.where(burning, INTENSITY[fuel], 0.05 + cooling)


def sensors(r, fire, c):
    rows, kinds = [], {}
    n_sources = 4
    clock = {s: int(r.choice([0, 0, 0, 2, -2, 3])) for s in range(n_sources)}
    bias = {s: r.normal(0, 0.06) for s in range(n_sources)}
    gain = {s: r.uniform(*c["gain"]) for s in range(n_sources)}
    noise = {s: c["noise"] * r.uniform(0.03, 0.14) for s in range(n_sources)}
    glint = [(r.integers(0, 58), r.integers(0, 58), r.integers(2, 6), r.integers(20, 60), r.integers(8, 24)) for _ in range(r.integers(0, 5))]
    blackout = {s: [(r.integers(5, 66), r.integers(5, 16)) for _ in range(r.integers(0, c["blackouts"]))] for s in range(n_sources)}
    stations = {s: (r.integers(0, N, 40), r.integers(0, N, 40)) for s in range(n_sources)}
    layout = r.permutation(["swath", "drone", "coarse", "ground"])
    delay_mean = {"swath": c["delay"] * r.uniform(0.5, 4), "drone": c["delay"] * r.uniform(0.2, 2), "coarse": c["delay"] * r.uniform(4, 14), "ground": c["delay"] * r.uniform(0.5, 6)}
    for s, kind in enumerate(layout):
        kinds[f"{kind.upper()}_{s}"] = kind
        name, every = f"{kind.upper()}_{s}", {"swath": 5, "drone": 3, "coarse": 8, "ground": 2}[kind]
        for step in range(1, 67):
            if step % every or any(a <= step < a + b for a, b in blackout[s]):
                continue
            truth = intensity(fire, step)
            if kind == "swath":
                row = r.integers(0, N - 12)
                ys, xs = np.meshgrid(np.arange(row, row + 12), np.arange(0, N, 2), indexing="ij")
                ys, xs = ys.ravel(), xs.ravel()
                if r.random() < 0.5:
                    ys, xs = xs, ys
                value = truth[ys, xs]
            elif kind == "drone":
                burning = np.argwhere((fire["arrival"] <= step) & (fire["end"] > step))
                cy, cx = burning[r.integers(0, len(burning))] if len(burning) and r.random() < 0.8 else r.integers(6, 58, 2)
                ys, xs = np.meshgrid(np.arange(max(cy - 6, 0), min(cy + 6, N)), np.arange(max(cx - 6, 0), min(cx + 6, N)), indexing="ij")
                keep = r.random(ys.size) < 0.6
                ys, xs = ys.ravel()[keep], xs.ravel()[keep]
                value = truth[ys, xs]
            elif kind == "coarse":
                block = uniform_filter(truth, 4, mode="nearest")
                ys, xs = np.meshgrid(np.arange(2, N, 4), np.arange(2, N, 4), indexing="ij")
                ys, xs = ys.ravel(), xs.ravel()
                value = block[ys, xs]
            else:
                ys, xs = stations[s]
                alive = ~((fire["end"][ys, xs] + 2 <= step))             # a station burns out
                ys, xs, value = ys[alive], xs[alive], truth[ys[alive], xs[alive]]
            value = gain[s] * value + bias[s] + r.normal(0, noise[s], len(ys))
            for gy, gx, gs, when, long in glint:
                if when <= step < when + long and kind != "ground":
                    value = np.where((ys >= gy) & (ys < gy + gs) & (xs >= gx) & (xs < gx + gs), value + 0.5, value)
            value = np.where(r.random(len(ys)) < 0.01, r.uniform(0.6, 1, len(ys)), value)
            lag = np.minimum(r.geometric(1 / (1 + delay_mean[kind]), len(ys)) - 1, 25) if kind != "coarse" else np.full(len(ys), int(delay_mean[kind]))
            lost = r.random(len(ys)) < 0.03
            rows.append(pd.DataFrame({"scenario_id": "S", "source_id": name, "cell": ys * N + xs, "event_step": step + clock[s],
                                      "available_step": np.where(lost, 9999, step + lag), "value": np.clip(value, 0, 1),
                                      "quality": np.clip(r.normal(0.8, 0.12, len(ys)) - 0.1 * (np.abs(value - truth[ys, xs]) > 0.3), 0.1, 1)}))
    readings = pd.concat(rows, ignore_index=True)
    readings = readings[readings["event_step"] >= 0]
    readings = pd.concat([readings, readings.sample(frac=0.02, random_state=1)], ignore_index=True)       # repeated packets
    return {"readings": readings, "clock": clock, "layout": list(kinds.values())}


def truth(fire, k):
    """Burning, affected, newly affected in 3 and in 6 steps."""
    a, e = fire["arrival"], fire["end"]
    affected = a <= k
    return affected & (e > k), affected, (a <= k + 3) & ~affected, (a <= k + 6) & ~affected
