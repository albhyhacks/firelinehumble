import numpy as np
import pytest

from tools import arrival, sim2


@pytest.fixture(scope="module")
def fire():
    return sim2.make(3)


def run(fire, k=30, readings=None, **kw):
    return arrival.run(fire["readings"] if readings is None else readings, k, fire["ignition"], fire["burnable"], fire["fuel"],
                       fire["elevation"], fire["wind_u"], fire["wind_v"], particles=24, sweeps=1, rounds=2, **kw)


def test_only_arrived_packets_are_used(fire):
    t = fire["readings"]
    arrived = t[t["available_step"] <= 30]
    assert len(arrived) < len(t)
    assert np.array_equal(run(fire)["affected"], run(fire, readings=arrived)["affected"])


def test_chances_are_valid_and_repeatable(fire):
    a, b = run(fire), run(fire)
    for key in ("affected", "burning", "new30", "new60"):
        assert a[key].min() >= 0 and a[key].max() <= 1 and np.array_equal(a[key], b[key])
        assert not a[key][~fire["burnable"]].any()
    assert (a["burning"] <= a["affected"] + 1e-12).all()
    assert (a["new60"] + a["affected"] <= 1 + 1e-12).all()            # a cell cannot be both affected and newly affected
    assert a["new60"].sum() >= a["new30"].sum() * 0.5


def test_a_barrier_without_a_gap_stops_the_front():
    ok = np.ones(arrival.N * arrival.N, bool).reshape(arrival.N, arrival.N)
    ok[:, 40] = False
    sources = 2
    theta = arrival.start(np.random.default_rng(0), sources, 1)[0]
    theta[:] = 0
    theta[arrival.A0], theta[arrival.LD:arrival.LD + 3] = np.log(1.0), np.log(10)
    ignition = 32 * arrival.N + 20
    got = arrival.field(theta, sources, ignition, ok.ravel(), np.ones(arrival.N * arrival.N, np.int64), np.zeros(arrival.N * arrival.N),
                        np.zeros(60), np.zeros(60), 60.0).reshape(arrival.N, arrival.N)
    assert np.isfinite(got[:, :40]).sum() > 500 and not np.isfinite(got[:, 40:]).any()


def test_wind_makes_the_front_faster_downwind():
    ok = np.ones(arrival.N * arrival.N, bool)
    theta = np.zeros(arrival.layout(1)[2])
    theta[arrival.A0], theta[arrival.G], theta[arrival.LD:arrival.LD + 3] = np.log(0.3), 0.15, np.log(10)
    ignition = 32 * arrival.N + 32
    wind_u = np.full(80, 8.0)                                         # towards east
    got = arrival.field(theta, 1, ignition, ok, np.ones(arrival.N * arrival.N, np.int64), np.zeros(arrival.N * arrival.N),
                        wind_u, np.zeros(80), 70.0).reshape(arrival.N, arrival.N)
    assert got[32, 42] < got[32, 22] and got[32, 42] < got[42, 32]


def test_simulator_is_independent_and_truth_is_consistent(fire):
    for name in ("sim2.py",):
        text = (arrival.__file__.replace("arrival.py", name))
        source = open(text).read()
        assert "fire_state" not in source and "arrival" not in source.split('"""')[2].split("def ")[0].replace("arrival time", "")
    burning, affected, new3, new6 = sim2.truth(fire, 30)
    assert not (burning & ~affected).any() and not (new6 & affected).any() and not (new3 & ~new6).any()


def test_no_organiser_truth_anywhere_in_v5():
    for name in ("arrival.py", "sim2.py", "m2_eval.py", "m2_stress.py"):
        assert "calibration_truth" not in open(arrival.__file__.replace("arrival.py", name)).read()
