"""Crew rules. Nothing here changes state: `advance` returns a new Unit for the world to keep.

`danger` is the earliest minute fire could reach each cell: -inf where it is burning now, and inf
where it never can (cut, burned out, cannot burn).
"""
import heapq
from dataclasses import dataclass, replace

import numpy as np
from numba import njit

from . import CONFIG
from .snapshot import N, STEP

C = CONFIG["crews"]
CELL = CONFIG["grid"]["cell_m"]
IDLE, TRAVELLING, CUTTING, RESTING = "idle", "travelling", "cutting", "resting"


@dataclass(frozen=True)
class Unit:
    id: str
    row: int
    col: int
    state: str = IDLE
    target: tuple = None     # cell to cut
    wait: tuple = None       # place to wait when there is nothing to cut
    worked: float = 0.0      # minutes already spent cutting the target
    heading: tuple = None    # next cell on the way, and minutes already spent walking to it
    walked: float = 0.0
    since_rest: int = 0
    rest_left: float = 0.0
    cells_cut: int = 0
    distance_m: float = 0.0

    @property
    def cell(self):
        return self.row, self.col


@njit(cache=True)
def _route(elevation, blocked, danger, row, col, now, step, safety, cell_m, speed, slowdown):
    n = elevation.shape[0]
    arrive = np.full((n, n), np.inf)
    parent = np.full((n, n), -1)
    arrive[row, col] = now
    queue = [(float(now), row * n + col)]
    while queue:
        t, k = heapq.heappop(queue)
        r, c = k // n, k % n
        if t > arrive[r, c]:
            continue
        for a in range(max(r - 1, 0), min(r + 2, n)):
            for b in range(max(c - 1, 0), min(c + 2, n)):
                if blocked[a, b]:
                    continue
                flat_m = cell_m * np.sqrt((a - r) ** 2 + (b - c) ** 2)
                there = t + (flat_m + slowdown * abs(elevation[a, b] - elevation[r, c])) / speed
                # The way is planned again every step, so only the coming step needs exact timing.
                if there < arrive[a, b] and danger[a, b] >= min(there, now + step) + safety:
                    arrive[a, b] = there
                    parent[a, b] = k
                    heapq.heappush(queue, (there, a * n + b))
    return arrive, parent


def route(snap, danger, start, now, safety=None):
    """Arrival minute at every cell a crew can safely walk to, and the cell before each."""
    return _route(snap.elevation, snap.blocked, danger, start[0], start[1], float(now), STEP,
                  C["safety_min"] if safety is None else safety, CELL, C["travel_m_per_min"], C["slope_slowdown"])


def _path(parent, goal):
    cells, k = [], goal[0] * N + goal[1]
    while parent[k // N, k % N] >= 0:
        cells.append((k // N, k % N))
        k = int(parent[k // N, k % N])
    return cells[::-1]


def cut_minutes(snap, cell):
    r, c = cell
    z = snap.elevation
    dy = (z[min(r + 1, N - 1), c] - z[max(r - 1, 0), c]) / (CELL * (min(r + 1, N - 1) - max(r - 1, 0)))
    dx = (z[r, min(c + 1, N - 1)] - z[r, max(c - 1, 0)]) / (CELL * (min(c + 1, N - 1) - max(c - 1, 0)))
    return C["cut_min"] * (1 + C["slope_slowdown"] * float(np.hypot(dx, dy)))


def can_finish(snap, danger, cell, start, worked=0.0):
    """Can a crew that starts cutting at `start` be done before fire could arrive?"""
    return start + cut_minutes(snap, cell) - worked + C["safety_min"] * (worked == 0) <= danger[cell]


def _walk(unit, arrive, parent, goal, t, end):
    """Walk towards `goal` until `end`. Returns the unit, the minute it stopped and cells entered."""
    trail = []
    for cell in _path(parent, goal):
        hop = arrive[cell] - arrive[unit.cell] - (unit.walked if unit.heading == cell else 0.0)
        if t + hop > end:
            walked = (unit.walked if unit.heading == cell else 0.0) + end - t
            return replace(unit, heading=cell, walked=walked), end, trail
        t += hop
        step_m = CELL * float(np.hypot(cell[0] - unit.row, cell[1] - unit.col))
        unit = replace(unit, row=cell[0], col=cell[1], heading=None, walked=0.0,
                       distance_m=unit.distance_m + step_m)
        trail.append((float(t), *cell))
    return unit, t, trail


def advance(unit, snap, danger, now):
    """One decision step of one crew: (unit, (cell, minute) it cut or None, cells it entered)."""
    t, end, trail = float(now), float(now + STEP), []

    if unit.target and unit.cell != unit.target:
        arrive, parent = route(snap, danger, unit.cell, now)
        if np.isfinite(arrive[unit.target]):
            unit, t, trail = _walk(replace(unit, state=TRAVELLING), arrive, parent, unit.target, t, end)
        else:
            unit = replace(unit, state=IDLE, target=None, worked=0.0)

    cut = None
    if unit.target and unit.cell == unit.target and t < end:
        if can_finish(snap, danger, unit.target, t, unit.worked):
            need = cut_minutes(snap, unit.target) - unit.worked
            if t + need > end:
                unit = replace(unit, state=CUTTING, worked=unit.worked + end - t)
            else:
                t += need
                cut, done = (unit.target, t), unit.since_rest + 1
                tired = done >= C["cells_before_rest"]
                unit = replace(unit, state=RESTING if tired else IDLE, target=None, worked=0.0,
                               cells_cut=unit.cells_cut + 1, since_rest=done,
                               rest_left=C["rest_min"] if tired else 0.0)
        else:
            unit = replace(unit, state=IDLE, target=None, worked=0.0)

    if unit.state == RESTING:
        left = unit.rest_left - (end - t)
        unit = replace(unit, rest_left=left) if left > 0 else replace(
            unit, state=IDLE, rest_left=0.0, since_rest=0)
    elif unit.state == IDLE and not cut and danger[unit.cell] < end + C["safety_min"]:
        # Nothing to do here and fire may come: go to the nearest place it cannot reach soon.
        # Escaping only has to beat the fire, not keep the usual spare time.
        arrive, parent = route(snap, danger, unit.cell, t, safety=0.0)
        haven = np.where(danger >= end + 2 * STEP + C["safety_min"], arrive, np.inf)
        if np.isfinite(haven).any():
            goal = tuple(int(x) for x in np.unravel_index(haven.argmin(), haven.shape))
            unit, t, more = _walk(unit, arrive, parent, goal, t, end)
            trail += more
    if unit.state == IDLE and not unit.target and not cut and not trail and unit.wait not in (None, unit.cell):
        arrive, parent = route(snap, danger, unit.cell, t)
        if np.isfinite(arrive[unit.wait]):
            unit, t, trail = _walk(unit, arrive, parent, unit.wait, t, end)
    return unit, cut, trail
