"""v5.3 forecast heads (docs/v5/PROTOCOL_V53.md): front velocity from a state estimate, with barrier-respecting travel distance.

    new_h(cell) = P(front reaches the cell within h steps) = logistic((speed*h - d) / (spread*speed*h + 1))
d: shortest path (cells, 8-neighbour, only over burnable ground) from the affected set; speed in cells per step from how fast the
affected radius grew over the last six steps; an optional wind factor along the path direction."""
import heapq

import numpy as np
from numba import njit
from scipy.ndimage import distance_transform_edt

N = 64


@njit(cache=True)
def geodesic(source, ok):
    """Shortest path length in cells from `source` cells over `ok` cells (8 neighbours, diagonal sqrt 2); inf where unreachable."""
    dist = np.full(N * N, np.inf)
    first = -1
    for c in range(N * N):
        if source[c]:
            first = c
            break
    if first < 0:
        return dist
    dist[first] = 0.0
    heap = [(0.0, first)]
    for c in range(first + 1, N * N):
        if source[c]:
            dist[c] = 0.0
            heapq.heappush(heap, (0.0, c))
    while len(heap) > 0:
        d, c = heapq.heappop(heap)
        if d > dist[c]:
            continue
        y, x = c // N, c % N
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                yy, xx = y + dy, x + dx
                if yy < 0 or yy >= N or xx < 0 or xx >= N:
                    continue
                q = yy * N + xx
                if not ok[q]:
                    continue
                nd = d + np.sqrt(dy * dy + dx * dx)
                if nd < dist[q]:
                    dist[q] = nd
                    heapq.heappush(heap, (nd, q))
    return dist


def radius(cells):
    return np.sqrt(max(cells, 1) / np.pi)


def speed_from_growth(area_now, area_before, steps=6.0, floor=0.05):
    return max((radius(area_now) - radius(area_before)) / steps, floor)


def head(affected, burnable, speed, wind=None, gain=0.0, spread=0.5, horizons=(3, 6)):
    """affected: probability or 0/1 grid; wind: (u, v) m/s at the issue time or None; gain: speed response per m/s along the wind."""
    aff = np.asarray(affected) >= 0.5
    ok = np.asarray(burnable, bool).ravel()
    ok = ok | aff.ravel()
    d = geodesic(aff.ravel(), ok).reshape(N, N)
    if wind is not None and gain:
        _, (iy, ix) = distance_transform_edt(~aff, return_indices=True)
        dy, dx = np.mgrid[0:N, 0:N]
        vy, vx = dy - iy, dx - ix
        norm = np.maximum(np.hypot(vy, vx), 1e-6)
        along = (wind[0] * vx + wind[1] * vy) / norm            # wind towards (u, v); the simulator's rows grow with v
        factor = np.exp(gain * along)
    else:
        factor = 1.0
    out = []
    for h in horizons:
        reach = speed * factor * h
        p = 1 / (1 + np.exp(-(reach - d) / (spread * reach + 1.0)))
        p = np.where(np.isfinite(d), p, 0.0) * (~aff) * np.asarray(burnable, bool)
        out.append(p)
    return out
