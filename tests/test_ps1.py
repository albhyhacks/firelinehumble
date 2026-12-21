"""The organiser-data pipeline: arrivals, bad readings, silence, and the physics it must keep. Made-up inputs only."""
import inspect

import numpy as np
import pandas as pd
import pytest

from tools import ps1, ps1_score

LAND = {"elevation": np.zeros((64, 64)), "density": np.full((64, 64), 0.8), "moisture": np.full((64, 64), 0.1),
        "land": np.full((64, 64), "grass"), "burnable": np.ones((64, 64), bool)}
AT = 32 * 64 + 32


def packets(*rows):
    return pd.DataFrame(rows, columns=["scenario_id", "source_id", "cell", "event_step", "available_step", "value", "quality"])


def test_a_reading_that_has_not_arrived_changes_nothing():
    early = [("A", "S", AT, 3, 3, .9, 1.0)]
    late = ("A", "S", AT + 1, 8, 30, .9, 1.0)
    for now, later in zip(ps1.fuse(packets(*early), "A", 10, AT, LAND["burnable"]), ps1.fuse(packets(*early, late), "A", 10, AT, LAND["burnable"])):
        np.testing.assert_array_equal(now, later)
    assert ps1.fuse(packets(*early, late), "A", 30, AT, LAND["burnable"])[1][32, 33] > 0.5


def test_silence_is_not_proof_and_fire_burns_out():
    ring = [("A", "S", AT + 64 * dr + dc, 2, 2, .9, 1.0) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if dr or dc]
    burning, affected, age, _, _ = ps1.fuse(packets(*ring), "A", 4, 0, LAND["burnable"])
    assert affected[32, 32] >= 0.8 and age[32, 32] == -1           # enclosed and never seen
    assert affected[32, 35] == 0                                    # nothing near it
    late = ps1.fuse(packets(*ring), "A", 60, 0, LAND["burnable"])[0]
    assert late[31, 31] < burning[31, 31] and (burning <= affected + 1e-12).all()


def test_conflicting_readings_are_weighed_by_quality_whatever_their_order():
    a, b = ("A", "S", AT, 3, 3, .95, 0.9), ("A", "T", AT, 3, 3, .05, 0.1)
    one, two = (ps1.fuse(packets(*r), "A", 5, 0, LAND["burnable"])[1] for r in ((a, b), (b, a)))
    np.testing.assert_array_equal(one, two)
    assert one[32, 32] > 0.5


def test_units_and_impossible_values():
    out = ps1.speed_ms(np.array([36.0, 10.0, -999.0, 342.0]), np.array(["km/h", "m/s", "m/s", "m/s"]))
    np.testing.assert_allclose(out[:2], [10.0, 10.0])
    assert np.isnan(out[2:]).all()


def state():
    a = np.zeros((64, 64))
    a[30:35, 30:35] = 1
    return a.copy(), a


@pytest.mark.parametrize("name", ["distance", "engine"])
def test_forecasts_are_probabilities_grow_with_time_spare_rock_and_repeat(name):
    land = {**LAND, "burnable": LAND["burnable"].copy()}
    land["burnable"][:, 36] = False
    wx = {"u": 8.0, "v": 0.0, "temp_c": 30.0, "humidity_pct": 30.0}
    model = ps1.distance_model()
    make = lambda: ps1.by_distance(model, *state(), land) if name == "distance" else ps1.by_engine(*state(), land, wx)
    half, hour = make()
    assert (half >= 0).all() and (hour <= 1).all() and (half <= hour + 1e-12).all()
    assert not hour[:, 36].any() and not hour[state()[1] == 1].any()
    np.testing.assert_array_equal(make()[1], hour)
    far = ps1.by_distance(model, *[np.pad(np.ones((1, 1)), ((0, 63), (0, 63)))] * 2, LAND)[1]
    assert far[0, 63] < far[0, 1]                                  # no wraparound at the edge


def test_the_engine_turns_with_the_wind_and_north_is_up_in_y():
    reach = lambda u, v: ps1.by_engine(*state(), LAND, {"u": u, "v": v, "temp_c": 30.0, "humidity_pct": 30.0})[1]
    east, west, north = reach(12.0, 0.0), reach(-12.0, 0.0), reach(0.0, 12.0)
    assert east[:, 35:].sum() > east[:, :30].sum() and west[:, :30].sum() > west[:, 35:].sum()
    assert north[35:].sum() > north[:30].sum()                     # larger y is north


def test_nothing_but_the_approved_scorer_reads_the_truth():
    assert "calibration_truth" not in inspect.getsource(ps1).split('"""', 2)[2]
    assert "--owner-approved" in inspect.getsource(ps1_score)


def test_v0_lite_runs_on_two_states_and_keeps_the_same_rules():
    wx = {"u": 8.0, "v": 0.0, "temp_c": 30.0, "humidity_pct": 30.0}
    before, after = np.zeros((64, 64)), state()[1]
    before[30:35, 30:33] = 1
    land = {**LAND, "burnable": LAND["burnable"].copy()}
    land["burnable"][:, 36] = False
    half, hour = ps1.by_trees(ps1.lite_model(), before, after, land, wx, 18)
    assert (half >= 0).all() and (hour <= 1).all() and (half <= hour + 1e-12).all()
    assert hour.any() and not hour[:, 36].any() and not hour[after == 1].any()


def test_lone_false_readings_are_not_taken_for_fire_and_a_front_is():
    """A block of hot cells round the ignition is fire; 5% of scattered hot readings elsewhere are not."""
    rng = np.random.default_rng(0)
    cell = rng.integers(0, 64 * 64, 6000)
    step = rng.integers(1, 31, 6000)
    row, col = cell // 64, cell % 64
    block = (abs(row - 32) <= 4) & (abs(col - 32) <= 4)
    hot = block | (rng.random(6000) < 0.05)
    t = pd.DataFrame({"scenario_id": "S", "cell": cell, "event_step": step, "available_step": step,
                      "value": np.where(hot, 0.9, 0.2), "quality": 0.8, "source_id": "A"})
    land = np.ones((64, 64))
    affected = ps1.front(t, "S", 30, 32 * 64 + 32, land)[1]
    assert (affected[30:35, 30:35] >= 0.5).all()
    far = np.ones((64, 64), bool)
    far[24:41, 24:41] = False
    assert (affected[far] >= 0.5).sum() == 0
    later = t.assign(available_step=np.where(t["event_step"] > 20, 99, t["available_step"]))
    assert np.array_equal(ps1.front(later, "S", 20, 32 * 64 + 32, land)[1],
                          ps1.front(t[t["event_step"] <= 20], "S", 20, 32 * 64 + 32, land)[1])
