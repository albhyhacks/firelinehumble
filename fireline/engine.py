"""Fire spread. Stateless: the same inputs always give the same ignition times."""
import heapq
from collections import namedtuple

import numpy as np
from numba import njit

from . import CONFIG
from .snapshot import N, STEP

CELL = CONFIG["grid"]["cell_m"]
Params = namedtuple("Params", CONFIG["spread"])
PARAMS = Params(**CONFIG["spread"])
_fuels = [CONFIG["fuels"][k] for k in sorted(CONFIG["fuels"])]
BASE = np.array([f["base"] for f in _fuels], float)
CHANCE = np.array([f["p"] for f in _fuels], float)


@njit(cache=True)
def _random(seed, cell, neighbour):
    """Number in 0-1 fixed by (seed, cell, neighbour), from the splitmix64 mixer."""
    x = np.uint64(seed)
    for part in (cell, neighbour):
        x = (x ^ np.uint64(part)) + np.uint64(0x9E3779B97F4A7C15)
        x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        x = x ^ (x >> np.uint64(31))
    return (x >> np.uint64(11)) * (1.0 / (1 << 53))


@njit(cache=True)
def cross(elevation, fuel, density, moisture, r, c, dr, dc, u, v, p, base, chance, cell_m):
    """Chance that fire spreads from (r, c) to its neighbour, and the minutes it takes."""
    a, b = r + dr, c + dc
    wet = moisture[a, b] / p.moisture_extinction
    if wet >= 1:
        return 0.0, np.inf
    damping = 1 + p.damp_1 * wet + p.damp_2 * wet**2 + p.damp_3 * wet**3
    damping = min(max(damping, 0.0), 1.0)
    distance = cell_m * np.sqrt(dr * dr + dc * dc)
    along = (u * dc - v * dr) * cell_m / distance  # row 0 is north
    wind_factor = min(max(np.exp(p.wind_coef * along), p.factor_min), p.factor_max)
    tan = (elevation[a, b] - elevation[r, c]) / distance
    slope = np.exp(np.sign(tan) * p.slope_coef * abs(tan) ** p.slope_power)
    slope = min(max(slope, p.factor_min), p.factor_max)
    gain = min(max(wind_factor * slope, p.gain_min), p.gain_max)
    odds = (1 - (1 - chance[fuel[a, b]] * density[a, b]) ** gain) * damping
    speed = base[fuel[r, c]] * wind_factor * slope * damping
    return odds, distance / min(max(speed, p.speed_min), p.speed_max)


@njit(cache=True)
def _spread(start, now, elevation, fuel, density, moisture, burnable, wind, cut, seed, t_end,
            p, base, chance, cell_m, step_min, certain):
    """Grow the fire from cells already lit in `start`. Arrivals at or before `now` have failed.

    With `certain`, every possible spread happens, which gives the earliest time fire could arrive.
    """
    n = start.shape[0]
    lit = start.copy()
    queue = [(0.0, 0) for _ in range(0)]
    for k in range(n * n):
        if lit[k // n, k % n] < np.inf:
            heapq.heappush(queue, (lit[k // n, k % n], k))
    while queue:
        t, k = heapq.heappop(queue)
        r, c = k // n, k % n
        if start[r, c] == np.inf:
            if lit[r, c] <= t or cut[r, c] <= t:
                continue
            lit[r, c] = t
        u, v = wind[min(int(t // step_min), len(wind) - 1)]
        for dr in range(-1, 2):
            for dc in range(-1, 2):
                a, b = r + dr, c + dc
                if (dr == 0 and dc == 0) or a < 0 or b < 0 or a >= n or b >= n:
                    continue
                if not burnable[a, b] or lit[a, b] < np.inf:
                    continue
                odds, minutes = cross(elevation, fuel, density, moisture, r, c, dr, dc, u, v,
                                      p, base, chance, cell_m)
                if odds <= 0 or (not certain and _random(seed, k, a * n + b) >= odds):
                    continue
                arrival = t + minutes
                if now < arrival <= t_end:
                    heapq.heappush(queue, (arrival, a * n + b))
    return lit


def _run(snap, start, now, wind, cut_time, seed, t_end, certain=False, speeds=1.0):
    return _spread(start, now, snap.elevation, snap.fuel, snap.density, snap.moisture, snap.burnable,
                   np.ascontiguousarray(wind, dtype=np.float64), np.asarray(cut_time, dtype=np.float64),
                   seed, float(t_end), PARAMS, BASE * speeds, CHANCE, CELL, STEP, certain)


def simulate(snap, wind_by_step, cut_time, seed, t_end, speeds=1.0):
    """Ignition time in minutes for every cell, inf where it never burns. `speeds` scales each fuel class."""
    start = np.full((N, N), np.inf)
    start[tuple(snap.ignition.T)] = 0.0
    start[np.asarray(cut_time) <= 0] = np.inf
    return _run(snap, start, -1.0, wind_by_step, cut_time, seed, t_end, speeds=speeds)


def forecast(snap, observed, now, wind_by_step, cut_time, seed, t_end):
    """Continue an observed fire from `now`. Observed times later than `now` are ignored.

    `wind_by_step` is indexed from minute 0: the observed wind so far, then the assumed wind.
    """
    start = np.where(np.asarray(observed) <= now, observed, np.inf).astype(np.float64)
    return _run(snap, start, float(now), wind_by_step, cut_time, seed, t_end)


def earliest(snap, observed, now, wind_by_step, cut_time, speeds=1.0):
    """Earliest time each cell could ignite if every spread attempt succeeds. Uses no seed."""
    start = np.where(np.asarray(observed) <= now, observed, np.inf).astype(np.float64)
    return _run(snap, start, float(now), wind_by_step, cut_time, 0, np.inf, True, speeds)
