from dataclasses import replace

import numpy as np

from fireline.advice import waiting
from fireline.synthetic import make_map
from fireline.world import World


def test_waiting_costs_land_and_asking_changes_nothing():
    w = World(make_map(8, 6), 8)
    obs = w.observe()
    a = waiting(obs)
    assert a == waiting(obs) and w.observe().units == obs.units
    assert [x["wait"] for x in a] == [30, 60, 120]
    assert a[-1]["extra_ha"] > 0  # a large fire: two lost hours must cost something


def test_no_advice_without_fire_or_crews():
    obs = World(make_map(8, 6), 8).observe()
    assert waiting(replace(obs, units=())) == []
    assert waiting(replace(obs, danger=np.full((64, 64), np.inf))) == []
