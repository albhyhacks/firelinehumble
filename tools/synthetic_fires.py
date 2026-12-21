"""Simulated fires with fallible sensors, for judging fire-state estimators. Not real fires, and not the estimator's model."""
import heapq

import numpy as np
import pandas as pd
from scipy.ndimage import uniform_filter

N, STEPS = 64, 66


def make(seed):
    r = np.random.default_rng(seed)
    fuel = uniform_filter(r.normal(0, 1, (N, N)), 7)
    fuel = np.exp(r.uniform(0.3, 0.9) * fuel / fuel.std())
    burnable = np.ones((N, N), bool)
    for _ in range(r.integers(0, 3)):                                   # rivers and roads, with gaps
        line, width, gap = r.integers(8, 56), r.integers(1, 3), r.integers(0, 50)
        river = np.zeros((N, N), bool)
        river[line:line + width] = True
        river[:, gap:gap + r.integers(4, 14)] = False
        burnable &= ~(river if r.random() < 0.5 else river.T)
    base, push = r.uniform(0.15, 0.6), r.uniform(0.3, 1.3)              # cells per step, strength of the wind
    shifts = np.sort(r.integers(10, 60, r.integers(0, 3)))
    winds = r.uniform(0, 2 * np.pi, len(shifts) + 1)
    y0, x0 = r.integers(18, 46, 2)
    burnable[y0, x0] = True
    spot = r.random() < 0.3
    starts = [(0.0, int(y0), int(x0))]
    if spot:
        angle, far = winds[0], r.uniform(10, 20)
        y1, x1 = int(np.clip(y0 + far * np.sin(angle), 1, N - 2)), int(np.clip(x0 + far * np.cos(angle), 1, N - 2))
        burnable[y1, x1] = True
        starts.append((float(r.integers(12, 40)), y1, x1))
    arrival, queue = np.full((N, N), np.inf), list(starts)
    heapq.heapify(queue)
    while queue:
        at, y, x = heapq.heappop(queue)
        if at >= arrival[y, x] or at > STEPS + 8:
            continue
        arrival[y, x] = at
        wind = winds[np.searchsorted(shifts, at, side="right")]
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                v, w = y + dy, x + dx
                if (dy or dx) and 0 <= v < N and 0 <= w < N and burnable[v, w] and not np.isfinite(arrival[v, w]):
                    along = np.cos(np.arctan2(dy, dx) - wind)
                    speed = base * fuel[v, w] * np.exp(push * (along - 0.4))
                    heapq.heappush(queue, (at + np.hypot(dy, dx) / max(speed, 0.02), v, w))
    low = r.integers(3, 9)
    out = arrival + r.uniform(low, low + r.integers(2, 14), (N, N))
    return {"seed": seed, "arrival": arrival, "out": out, "burnable": burnable, "ignition": int(y0 * N + x0),
            "spot": bool(spot), **sensors(r, arrival, out)}


def sensors(r, arrival, out):
    rows, hits = [], []
    clustered = r.random() < 0.4
    patches = [(r.integers(0, 60), r.integers(0, 60), r.integers(2, 5)) for _ in range(r.integers(2, 7))] if clustered else []
    smoke = (r.integers(0, 44), r.integers(0, 44), r.integers(10, 21), r.integers(0, 50), r.integers(8, 20))
    for i in range(4):
        hit, false, warm = r.uniform(0.2, 0.9), r.uniform(0.01, 0.1), r.uniform(0.0, 0.2)
        hits.append(hit)
        per_step, footprint, slow = r.integers(30, 130), r.random() < 0.6, r.uniform(0.3, 3.0)
        dark = [(r.integers(0, 60), r.integers(6, 16)) for _ in range(r.integers(0, 3))]
        for step in range(1, STEPS + 1):
            if any(a <= step < a + b for a, b in dark):
                continue
            if footprint:
                h, w = r.integers(12, 33, 2)
                y, x = r.integers(0, N - h), r.integers(0, N - w)
                ys, xs = y + r.integers(0, h, per_step), x + r.integers(0, w, per_step)
            else:
                ys, xs = r.integers(0, N, (2, per_step))
            sy, sx, size, when, long = smoke
            keep = ~((ys >= sy) & (ys < sy + size) & (xs >= sx) & (xs < sx + size) & (when <= step < when + long))
            ys, xs = ys[keep], xs[keep]
            burning = (arrival[ys, xs] <= step) & (step < out[ys, xs])
            burned = out[ys, xs] <= step
            rate = np.where(burning, hit, np.where(burned, max(warm, false), false))
            for py, px, ps in patches:
                rate = np.where((ys >= py) & (ys < py + ps) & (xs >= px) & (xs < px + ps), np.maximum(rate, 0.6), rate)
            hot = r.random(len(ys)) < rate
            value = np.where(hot, r.uniform(0.7, 1.0, len(ys)), r.uniform(0.0, 0.69, len(ys)) ** 1.0)
            delay = np.minimum(r.geometric(1 / (1 + slow), len(ys)) - 1, 12)
            available = np.where(r.random(len(ys)) < 0.03, 999, step + delay)
            quality = np.clip(r.normal(0.8, 0.12, len(ys)), 0.1, 1)
            rows.append(pd.DataFrame({"scenario_id": "S", "source_id": f"S{i}", "cell": ys * N + xs, "event_step": step,
                                      "available_step": available, "value": value, "quality": quality}))
    return {"readings": pd.concat(rows, ignore_index=True), "clustered": bool(clustered), "weak": bool(np.mean(hits) < 0.5)}


def truth(fire, k):
    """Burning, affected, newly affected in 3 and in 6 steps, as the organisers' column names suggest."""
    a, out = fire["arrival"], fire["out"]
    affected = a <= k
    return affected & (k < out), affected, (a <= k + 3) & ~affected, (a <= k + 6) & ~affected
