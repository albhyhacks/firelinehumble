"""Simple tactics. A policy sees only the Observation and returns {unit id: cell to cut}."""
import numpy as np

from .snapshot import N
from .units import IDLE, can_finish, route


def none(obs):
    return {}


def fire_edge(obs):
    """Cells touching the fire that could still ignite and are not cut."""
    lit = np.pad(obs.ignition < np.inf, 1)
    touching = np.zeros_like(obs.snap.burnable)
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            touching |= lit[1 + dr:N + 1 + dr, 1 + dc:N + 1 + dc]
    return touching & np.isfinite(obs.danger)


def nearest(obs):
    """Each free crew takes the nearest unclaimed cell next to the fire that it can finish in time.

    If it can finish none, it heads for the nearest one anyway and chooses again on the way.
    """
    edge = fire_edge(obs)
    for u in obs.units:
        if u.target:
            edge[u.target] = False
    orders = {}
    for u in obs.units:
        if u.state != IDLE:
            continue
        arrive, _ = route(obs.snap, obs.danger, u.cell, obs.now)
        cells = [tuple(int(x) for x in c) for c in np.argwhere(edge & np.isfinite(arrive))]
        ready = [c for c in cells if can_finish(obs.snap, obs.danger, c, arrive[c])]
        if cells:
            orders[u.id] = min(ready or cells, key=lambda c: arrive[c])
            edge[orders[u.id]] = False
    return orders
