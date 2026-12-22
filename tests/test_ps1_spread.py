"""The learned spread chances point the physical way and a forecast follows the wind. Needs no organiser package."""
import numpy as np

from tools import ps1_spread as S


def flat_land():
    n = S.N
    return {"elevation": np.zeros((n, n)), "density": np.full((n, n), 0.6), "moisture": np.full((n, n), 0.2),
            "burnable": np.full((n, n), True)}


def test_weights_point_the_physical_way():
    w = S.weights()
    coef = dict(zip(w["features"], w["coef"]))
    assert coef["fuel_density"] > 0 and coef["moisture"] < 0 and coef["slope_deg"] > 0 and coef["wind_toward_target_ms"] > 0
    assert w["rows"] == 12120 and w["scenarios"] == 120


def test_chances_are_probabilities_and_follow_the_wind():
    p = S.chances(flat_land(), {"u": 8.0, "v": 0.0}, S.weights())       # wind blowing towards the east
    assert p.min() >= 0 and p.max() <= 1
    east, west = S.STEPS.index((0, 1)), S.STEPS.index((0, -1))
    assert p[east, 30, 30] > p[west, 30, 30]                              # lit from the west, downwind: likelier


def test_forecast_spreads_downwind_and_keeps_its_limits():
    burning = np.zeros((S.N, S.N))
    burning[32, 32] = 1
    n3, n6 = S.forecast(burning, burning.copy(), flat_land(), {"u": 8.0, "v": 0.0}, S.weights(), 6, runs=100, start="burning")
    assert (n3 <= n6 + 1e-12).all() and n6.max() <= 1 and n6[32, 32] == 0
    assert n6[32, 34] > n6[32, 30]                                         # more new fire east of the start than west
