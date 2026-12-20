import json

import numpy as np
import pytest

from fireline import CONFIG, ai, ai_region as region
from fireline.snapshot import N, load
from fireline.synthetic import make_map

FIRES = {"x": np.array([0.0, 100.0, 9000.0]), "y": np.zeros(3), "t": np.array([17000.4, 17400.2, 17420.9]), "year": np.array([2016, 2017, 2017])}


def test_history_never_sees_this_year_or_later():
    at = np.zeros(3), np.zeros(3), np.array([2016, 2017, 2018])
    seen = region.past_fires(*at, FIRES, 1)
    assert seen[0] == 0 and 0 < seen[1]
    without = {k: v[:1] for k, v in FIRES.items()}  # fires of 2017 change nothing for 2017
    assert region.past_fires(*at, without, 1)[1] == seen[1] and region.past_fires(*at, without, 1)[2] < seen[2]


def test_recent_fires_leave_out_the_last_days_and_the_future():
    count = lambda day, km=None: region.recent_fires(np.zeros(1), np.zeros(1), np.array([day]), FIRES, km)[0]
    assert [count(d) for d in (17399, 17400, 17403, 17404, 17430, 17431)] == [0, 0, 0, 1, 2, 1]
    assert count(17430, km=5) == 1  # the other one is 9 km away


def test_calibration_recovers_a_known_chance():
    rng = np.random.default_rng(0)
    s = rng.normal(-3, 1, 200000)
    found = rng.random(len(s)) < 1 / (1 + np.exp(-(-6 + 1.5 * s + np.log(1000))))
    a, b = region._calibrate(1 / (1 + np.exp(-s)), found, np.full(len(s), 1000.0))
    assert a == pytest.approx(-6, abs=0.15) and b == pytest.approx(1.5, abs=0.05)


def test_development_never_opens_the_test_years(monkeypatch, tmp_path):
    monkeypatch.setitem(region.MAKERS, "forest", region.MAKERS["simple"])
    with np.load(region.TABLE) as z:
        t = dict(z)
    last = t["year"] > CONFIG["ai"]["years"]["check"][1]
    few = last | (np.random.default_rng(0).random(len(last)) < 0.1) | t["found"]
    t = {k: v if k == "features" else v[few] for k, v in t.items()}
    t["x"][last[few]] = np.nan
    t["found"][last[few]] ^= True
    np.savez(tmp_path / "spoilt.npz", **t)
    keep = ~last[few]
    np.savez(tmp_path / "short.npz", **{k: v if k == "features" else v[keep] for k, v in t.items()})
    assert region.train(table_path=tmp_path / "spoilt.npz") == region.train(table_path=tmp_path / "short.npz")


def test_a_table_with_other_features_is_refused(tmp_path):
    np.savez(tmp_path / "t.npz", features=np.array(["temp_c"]))
    with pytest.raises(AssertionError, match="other features"):
        region.train(table_path=tmp_path / "t.npz")


def test_only_the_ooty_map_uses_it():
    ooty, other = load(region.ROOT / "data" / "ooty.npz"), make_map(8)
    assert region.predict(other, 5.0) is None
    chance = ai.predict(ooty, (2.0, 0.0))
    assert chance.shape == (N, N) and np.isfinite(chance).all() and (chance[~ooty.burnable] == 0).all()
    assert 0 < chance.max() < 0.01
    assert np.allclose(chance[ooty.burnable], region.predict(ooty, 2.0)[ooty.burnable])


def test_saved_score_belongs_to_the_saved_table():
    s = json.loads(region.SCORE.read_text())
    with np.load(region.TABLE) as z:
        assert np.isfinite(z["x"]).all() and list(z["features"]) == region.FEATURES
        assert s["test"]["test_detections"] == (z["found"] & (z["year"] >= CONFIG["ai"]["years"]["test"][0])).sum()
    # What is required was set before the run. The result is reported either way.
    assert s["passes_development"] and s["test"]["passes"] == (s["test"]["gain_95_range"][0] > 0)
