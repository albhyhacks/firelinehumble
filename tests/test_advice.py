from dataclasses import replace

import numpy as np

from fireline.advice import Reserve, advise, enough, nearest_first
from fireline.synthetic import make_map
from fireline.world import World


def test_enough_takes_the_fewest_crews_that_are_about_as_good():
    assert enough([50, 20, 10.9, 10.0]) == 3
    assert enough([104, 100.0]) == 1  # within 5%
    assert enough([50, 40, 30]) == 3


def test_advice_is_complete_repeatable_and_changes_nothing():
    w = World(make_map(8, 6), 8)
    obs = w.observe()
    a = advise(obs)
    assert a == advise(obs) and w.observe().units == obs.units
    assert [x["wait"] for x in a["waits"]] == [0, 30, 60, 120] and len(a["crews"]) == 6
    assert a["waits"][0]["ha"] == a["crews"][-1]["ha"]
    assert a["waits"][-1]["ha"] > a["waits"][0]["ha"]  # a large fire: two lost hours must cost something
    assert a["send"] == nearest_first(obs)[:a["enough"]]


def test_no_advice_without_fire_or_crews():
    obs = World(make_map(8, 6), 8).observe()
    assert advise(replace(obs, units=())) is None
    assert advise(replace(obs, danger=np.full((64, 64), np.inf))) is None


def test_reserve_only_grows_and_the_rest_stay_put():
    snap, policy, sizes = make_map(8, 6), Reserve(), []
    w = World(snap, 8)

    def watched(obs):
        orders = policy(obs)
        sizes.append(len(policy.sent))
        assert set(orders) <= set(policy.sent)
        return orders

    w.run(watched)
    assert sizes == sorted(sizes) and 1 <= sizes[0] <= 6
    assert policy.crew_minutes <= 6 * (w.now - 120)
