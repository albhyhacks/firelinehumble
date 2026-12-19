"""Fast forecast of fire and crews together, used to score every choice with the same crew rules.

Cells are flat indices (row * N + col). Direction d runs over the 8 neighbours in row order.
"""
import heapq
from copy import copy

import numpy as np
from numba import njit

from . import CONFIG
from .engine import BASE, CELL, CHANCE, PARAMS, _random, cross
from .snapshot import N, STEP
from .units import CUTTING, TRAVELLING, C, cut_minutes, route
from .world import BURN

LEARN = CONFIG["learning"]
MOVES = np.array([(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)])


@njit(cache=True)
def _tables(elevation, fuel, density, moisture, burnable, blocked, u, v, p, base, chance, cell_m, moves,
            speed, slowdown):
    """Per cell and direction: neighbour, spread chance, spread minutes, crew walking minutes."""
    n = elevation.shape[0]
    near = np.full((n * n, 8), -1)
    odds, minutes, walk = np.zeros((n * n, 8)), np.full((n * n, 8), np.inf), np.full((n * n, 8), np.inf)
    for k in range(n * n):
        r, c = k // n, k % n
        for d in range(8):
            dr, dc = moves[d]
            a, b = r + dr, c + dc
            if a < 0 or b < 0 or a >= n or b >= n:
                continue
            near[k, d] = a * n + b
            if not blocked[a, b]:
                rise = abs(elevation[a, b] - elevation[r, c])
                walk[k, d] = (cell_m * np.sqrt(dr * dr + dc * dc) + slowdown * rise) / speed
            if burnable[r, c] and burnable[a, b]:
                odds[k, d], minutes[k, d] = cross(elevation, fuel, density, moisture, r, c, dr, dc, u, v,
                                                  p, base, chance, cell_m)
    return near, odds, minutes, walk


def tables(snap, wind, speeds=1.0):
    return _tables(snap.elevation, snap.fuel, snap.density, snap.moisture, snap.burnable, snap.blocked,
                   float(wind[0]), float(wind[1]), PARAMS, BASE * speeds, CHANCE, CELL, MOVES,
                   float(C["travel_m_per_min"]), float(C["slope_slowdown"]))


def opening(obs, wind_by_step, speeds=1.0):
    """Spread already under way at `now`, with the wind that was blowing when each cell lit.

    Columns: arrival minute, source, target, chance.
    """
    snap, rows, base = obs.snap, [], BASE * speeds
    for r, c in np.argwhere(obs.ignition < np.inf):
        t = obs.ignition[r, c]
        u, v = wind_by_step[min(int(t // STEP), len(wind_by_step) - 1)]
        for dr, dc in MOVES:
            a, b = r + dr, c + dc
            if 0 <= a < N and 0 <= b < N and snap.burnable[a, b] and obs.ignition[a, b] == np.inf \
                    and obs.cut_time[a, b] == np.inf:
                odds, minutes = cross(snap.elevation, snap.fuel, snap.density, snap.moisture, r, c, dr, dc,
                                      u, v, PARAMS, base, CHANCE, CELL)
                if odds > 0 and t + minutes > obs.now:
                    rows.append((t + minutes, r * N + c, a * N + b, odds))
    return np.array(rows, float).reshape(-1, 4)


@njit(cache=True)
def _pick(start, t, rank, edge, n_edge, danger, near, walk, cut_min, safety, step, arrive, parent):
    """Cell a free crew should take: its best-ranked line cell it can finish, else the `nearest` rule."""
    arrive[:] = np.inf
    parent[:] = -1
    arrive[start] = t
    queue = [(t, start)]
    todo = 0
    best = len(rank) + 1
    for k in range(len(rank)):
        if rank[k] > 0:
            todo += 1
            best = min(best, rank[k])
    line, line_rank, ready, anyway, seen = -1, len(rank) + 1, -1, -1, 0
    while queue:
        now, k = heapq.heappop(queue)
        if now > arrive[k]:
            continue
        fits = now + cut_min[k] + safety <= danger[k]
        if rank[k] > 0:
            todo -= 1
            if fits and rank[k] < line_rank:
                line, line_rank = k, rank[k]
                if line_rank == best:
                    break
        if edge[k]:
            seen += 1
            if anyway < 0:
                anyway = k
            if fits and ready < 0:
                ready = k
        if todo == 0 and (line >= 0 or ready >= 0 or seen == n_edge):
            break
        for d in range(8):
            j = near[k, d]
            if j >= 0:
                there = now + walk[k, d]
                if there < arrive[j] and danger[j] >= min(there, t + step) + safety:
                    arrive[j] = there
                    parent[j] = k
                    heapq.heappush(queue, (there, j))
    if line >= 0:
        return line
    return ready if ready >= 0 else anyway


@njit(cache=True)
def _walk_to(start, t, goal, haven, danger, near, walk, safety, step, arrive, parent):
    """Shortest safe way to `goal`, or if it is -1 to the nearest cell safe until `haven`. Returns the cell."""
    arrive[:] = np.inf
    parent[:] = -1
    arrive[start] = t
    queue = [(t, start)]
    while queue:
        now, k = heapq.heappop(queue)
        if now > arrive[k]:
            continue
        if k == goal or (goal < 0 and danger[k] >= haven):
            return k
        for d in range(8):
            j = near[k, d]
            if j >= 0:
                there = now + walk[k, d]
                if there < arrive[j] and danger[j] >= min(there, t + step) + safety:
                    arrive[j] = there
                    parent[j] = k
                    heapq.heappush(queue, (there, j))
    return -1


@njit(cache=True)
def _trace(path, k, arrive, parent):
    path.clear()
    while k >= 0:
        path.append((arrive[k], k))
        k = parent[k]
    path.reverse()


@njit(cache=True)
def _rollout(lit0, cut0, spread, now, t_end, seed, near, odds, minutes, walk, cut_min, burn,
             place0, target0, arrive0, worked0, free0, since0, lines, safety, step, look, capacity, rest):
    """Play fire and crews to `t_end`: (ignition, cut time, did the fire stop spreading)."""
    m, crews = len(lit0), len(place0)
    lit, cut = lit0.copy(), cut0.copy()
    place, target, free, since = place0.copy(), target0.copy(), free0.copy(), since0.copy()
    reach, worked, started = arrive0.copy(), worked0.copy(), worked0 > 0
    path = [[(0.0, 0) for _ in range(0)] for _ in range(crews)]
    arrive, parent = np.empty(m), np.empty(m, np.int64)
    danger, rank = np.empty(m), np.zeros(m, np.int64)
    touched, edge = np.zeros(m, np.bool_), np.zeros(m, np.bool_)
    queue, threats = [(0.0, 0) for _ in range(0)], [(0.0, 0) for _ in range(0)]
    fire = [k for k in range(m) if lit[k] < np.inf]
    for k in fire:
        for d in range(8):
            if near[k, d] >= 0:
                touched[near[k, d]] = True
    for i in range(len(spread)):
        t, source, j, chance = spread[i]
        threats.append((t, int(j)))
        if t <= t_end and _random(seed, int(source), int(j)) < chance:
            heapq.heappush(queue, (t, int(j)))

    at = now
    while at < t_end:
        threats = [x for x in threats if x[0] > at and lit[x[1]] == np.inf and cut[x[1]] == np.inf]
        if not threats:
            return lit, cut, True
        if crews:
            # Same danger map as the real world: every spread succeeds, as far ahead as crews care.
            danger[:] = np.inf
            ahead = [(0.0, 0) for _ in range(0)]
            for t, j in threats:
                if t < danger[j]:
                    danger[j] = t
                    if t <= at + look:
                        heapq.heappush(ahead, (t, j))
            while ahead:
                t, k = heapq.heappop(ahead)
                if t > danger[k]:
                    continue
                for d in range(8):
                    j = near[k, d]
                    if j >= 0 and odds[k, d] > 0 and lit[j] == np.inf and cut[j] == np.inf:
                        there = t + minutes[k, d]
                        if there < danger[j] and there <= at + look:
                            danger[j] = there
                            heapq.heappush(ahead, (there, j))
            for k in fire:
                danger[k] = np.inf if lit[k] + burn[k] <= at else -np.inf
            n_edge = 0
            for k in range(m):
                edge[k] = touched[k] and lit[k] == np.inf and danger[k] < np.inf
                n_edge += edge[k]
            for i in range(crews):  # claimed cells, after dropping the ones that have burned
                if target[i] >= 0:
                    if lit[target[i]] < np.inf:
                        target[i] = -1
                        for t, k in path[i]:
                            if t <= at:
                                place[i] = k
                    elif edge[target[i]]:
                        edge[target[i]] = False
                        n_edge -= 1

        for i in range(crews):
            if target[i] < 0 and free[i] <= at:
                for x in range(lines.shape[1]):
                    k = lines[i, x]
                    if k >= 0 and lit[k] == np.inf and cut[k] == np.inf:
                        rank[k] = x + 1
                        for o in range(crews):
                            if target[o] == k:
                                rank[k] = 0
                k = _pick(place[i], at, rank, edge, n_edge, danger, near, walk, cut_min, safety, step,
                          arrive, parent)
                for x in range(lines.shape[1]):
                    if lines[i, x] >= 0:
                        rank[lines[i, x]] = 0
                if k >= 0:
                    target[i], reach[i], worked[i], started[i] = k, arrive[k], 0.0, False
                    if edge[k]:
                        edge[k] = False
                        n_edge -= 1
                    _trace(path[i], k, arrive, parent)
            k = target[i]
            if k >= 0 and reach[i] > at:
                # Still walking: the whole way is checked again every step, as in the real world.
                safe = len(path[i]) > 0
                for t, j in path[i]:
                    if t <= at:
                        place[i] = j
                    elif danger[j] < min(t, at + step) + safety:
                        safe = False
                if not safe:
                    if _walk_to(place[i], at, k, 0.0, danger, near, walk, safety, step, arrive, parent) < 0:
                        target[i] = k = -1
                    else:
                        _trace(path[i], k, arrive, parent)
                        reach[i] = arrive[k]
                if k >= 0:
                    for t, j in path[i]:
                        if t <= at + step:
                            place[i] = j
            if k < 0:
                if free[i] <= at and danger[place[i]] < at + step + safety:
                    k = _walk_to(place[i], at, -1, at + 3 * step + safety, danger, near, walk, 0.0, step,
                                 arrive, parent)
                    if k >= 0:
                        _trace(path[i], k, arrive, parent)
                        for t, j in path[i]:
                            if t <= at + step:
                                place[i] = j
                continue
            if reach[i] >= at + step:
                continue
            begin = max(reach[i], at)
            need = cut_min[k] - worked[i]
            if begin + need + (0.0 if started[i] else safety) > danger[k]:
                place[i], target[i] = k, -1
                continue
            started[i] = True
            place[i] = k
            if begin + need > at + step:
                worked[i] += at + step - begin
                reach[i] = at + step
                continue
            cut[k] = begin + need
            target[i], free[i] = -1, cut[k]
            since[i] += 1
            if since[i] >= capacity:
                since[i], free[i] = 0, cut[k] + rest

        while queue and queue[0][0] <= at + step:
            t, k = heapq.heappop(queue)
            if lit[k] <= t or cut[k] <= t:
                continue
            lit[k] = t
            fire.append(k)
            for d in range(8):
                j = near[k, d]
                if j < 0:
                    continue
                touched[j] = True
                if odds[k, d] > 0 and lit[j] == np.inf and cut[j] > t:
                    there = t + minutes[k, d]
                    threats.append((there, j))
                    if there <= t_end and _random(seed, k, j) < odds[k, d]:
                        heapq.heappush(queue, (there, j))
        at += step
    for t, j in threats:
        if t > at and lit[j] == np.inf and cut[j] == np.inf:
            return lit, cut, False
    return lit, cut, True


def learn_speeds(obs, wind_by_step):
    """Speed factor per fuel class that best explains when cells lit, 1 where the fire says too little.

    A lit cell may have caught from any burning neighbour. The right neighbours all give the same factor
    and the wrong ones scatter, so the factor with the most votes wins.
    """
    snap, votes = obs.snap, {}
    for a, b in np.argwhere((obs.ignition > 0) & (obs.ignition < np.inf)):
        for dr, dc in MOVES:
            r, c = a - dr, b - dc
            if 0 <= r < N and 0 <= c < N and obs.ignition[r, c] < obs.ignition[a, b]:
                u, v = wind_by_step[min(int(obs.ignition[r, c] // STEP), len(wind_by_step) - 1)]
                _, minutes = cross(snap.elevation, snap.fuel, snap.density, snap.moisture, r, c, dr, dc, u, v,
                                   PARAMS, BASE, CHANCE, CELL)
                votes.setdefault(int(snap.fuel[r, c]), []).append(minutes / (obs.ignition[a, b] - obs.ignition[r, c]))
    speeds, width = np.ones(len(BASE)), LEARN["width"]
    for fuel, ratio in votes.items():
        ratio = np.log(ratio)
        ratio = ratio[np.abs(ratio) <= np.log(LEARN["limit"]) + width]
        if len(ratio):
            near = np.abs(ratio[:, None] - ratio) < width
            best = near.sum(axis=1).argmax()
            if near[best].sum() >= LEARN["votes"]:
                speeds[fuel] = np.clip(np.exp(np.median(ratio[near[best]])), 1 / LEARN["limit"], LEARN["limit"])
    return speeds


class Forecast:
    """Everything about one moment that all choices share. Wind is held at its latest reading."""

    def __init__(self, obs, wind_by_step, horizon, look, speeds=1.0):
        snap = obs.snap
        self.obs, self.t_end, self.look = obs, float(obs.now + horizon), float(look)
        self.speeds = speeds
        self._blow(wind_by_step[-1])
        self.spread = opening(obs, wind_by_step, speeds)
        self.lit, self.cut = np.array(obs.ignition).ravel(), np.array(obs.cut_time).ravel()
        self.cut_min = np.array([cut_minutes(snap, (r, c)) for r in range(N) for c in range(N)])
        self.burn = BURN[snap.fuel].ravel()

    def _blow(self, wind):
        self.wind = wind
        self.near, self.odds, self.minutes, self.walk = tables(self.obs.snap, wind, self.speeds)

    def with_wind(self, wind):
        """The same moment with a different wind from now on."""
        other = copy(self)
        other._blow(wind)
        return other

    def play(self, seed, lines=None, keep_targets=False, cut=None):
        """One random fire. `lines` holds a cell list per crew; None means no crews at all.

        `keep_targets` lets crews finish walking to their present cell. Crews already cutting always do.
        """
        units = self.obs.units if lines is not None else ()
        busy = [u.state == CUTTING or (keep_targets and u.state == TRAVELLING and u.target) for u in units]
        place = [u.row * N + u.col for u in units]
        target = [u.target[0] * N + u.target[1] if b else -1 for u, b in zip(units, busy)]
        reach = [self._arrival(u) if b else 0.0 for u, b in zip(units, busy)]
        queues = np.full((len(units), max([len(q) for q in lines or ()] + [1])), -1)
        for i, q in enumerate(lines or ()):
            queues[i, :len(q)] = q
        lit, cut, held = _rollout(
            self.lit, self.cut if cut is None else np.minimum(self.cut, cut), self.spread,
            float(self.obs.now), self.t_end, seed, self.near, self.odds, self.minutes, self.walk,
            self.cut_min, self.burn, np.array(place, np.int64), np.array(target, np.int64),
            np.array(reach, float), np.array([u.worked for u in units], float),
            np.array([self.obs.now + u.rest_left for u in units], float),
            np.array([u.since_rest for u in units], np.int64), queues, float(C["safety_min"]), float(STEP),
            self.look, C["cells_before_rest"], float(C["rest_min"]))
        return lit, cut, held

    def _arrival(self, unit):
        if unit.cell == unit.target:
            return float(self.obs.now)
        arrive, _ = route(self.obs.snap, self.obs.danger, unit.cell, self.obs.now)
        return float(arrive[unit.target]) - unit.walked
