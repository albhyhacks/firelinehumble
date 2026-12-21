import numpy as np
import pytest

from tools import fire_state, synthetic_fires as S


@pytest.fixture(scope="module")
def fire():
    return S.make(3)


def run(fire, k=30, readings=None):
    return fire_state.estimate(fire["readings"] if readings is None else readings, "S", k, fire["ignition"], fire["burnable"])


def test_only_arrived_past_readings_are_used(fire):
    t = fire["readings"]
    seen = t[(t["available_step"] <= 30) & (t["event_step"] <= 30)]
    assert len(seen) < len(t)
    assert np.array_equal(run(fire)["affected"], run(fire, readings=seen)["affected"])


def test_chances_are_valid_repeatable_and_keep_off_unburnable_ground(fire):
    made = run(fire)
    for key in ("burning", "affected"):
        assert made[key].min() >= 0 and made[key].max() <= 1
        assert not made[key][~made["can"]].any()
    assert (made["burning"] <= made["affected"] + 1e-12).all()
    assert np.array_equal(made["affected"], run(fire)["affected"])
    early, late = fire_state.carry(made)
    assert early.min() >= 0 and (late >= early - 1e-9).all() and late.max() <= 1


def test_no_readings_still_gives_a_small_fire_round_the_ignition(fire):
    made = run(fire, k=12, readings=fire["readings"].iloc[:0])
    assert made["affected"].ravel()[fire["ignition"]] == 1
    assert (made["affected"] >= 0.5).sum() < 200


def test_simulated_truth_is_consistent(fire):
    burning, affected, new3, new6 = S.truth(fire, 30)
    assert not (burning & ~affected).any() and not (new6 & affected).any() and not (new3 & ~new6).any()
