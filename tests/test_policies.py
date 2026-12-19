from dataclasses import replace

import numpy as np

from conftest import flat
from fireline.policies import fire_edge, nearest, none
from fireline.world import World


def view(units):
    """First view of a fire that is still active, with crews at the given cells."""
    units = [{"id": f"u{k}", "row": r, "col": c} for k, (r, c) in enumerate(units)]
    return World(replace(flat(wind=(3.0, 0.0)), units=units), 3).observe()


def test_none_gives_no_orders():
    assert none(view([(5, 5)])) == {}


def test_nearest_sends_each_crew_to_its_own_edge_cell():
    obs = view([(32, 50), (32, 50), (10, 32)])
    edge, orders = fire_edge(obs), nearest(obs)
    assert len(orders) == len(set(orders.values())) == 3
    assert all(edge[c] and np.isinf(obs.ignition[c]) for c in orders.values())


def test_nearest_leaves_busy_crews_and_their_cells_alone():
    obs = view([(32, 50), (32, 50)])
    first = nearest(obs)["u0"]
    busy = replace(obs.units[0], target=first, state="travelling")
    orders = nearest(replace(obs, units=(busy, obs.units[1])))
    assert set(orders) == {"u1"} and orders["u1"] != first
