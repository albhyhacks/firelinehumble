import json

import numpy as np
import pytest

from fireline import CONFIG, ai
from fireline.snapshot import N
from fireline.synthetic import make_map

SPANS = [range(a, b + 1) for a, b in CONFIG["ai"]["years"].values()]


def made_up_table(path, seed=0):
    """Hot days near roads catch fire: a table where the answer is known."""
    rng, n = np.random.default_rng(seed), 12000
    x = rng.random((n, len(ai.FEATURES))) * [30, 60, 30, 8, 0.1, 1, 30, 3000, 1, 1, 1, 1, 1] + [10, 20, 0, 1, 0.03, 0, 0, 0, 0, 0, 0, 0, 0]
    years = np.arange(2012, 2026)
    score = 0.25 * (x[:, 0] - 30) - x[:, 7] / 800
    np.savez(path, x=x.astype(np.float32), found=rng.random(n) < 0.2 / (1 + np.exp(-score)), year=rng.choice(years, n).astype(np.int16),
             day=rng.integers(15000, 20000, n), years=years, cell_days=np.full(len(years), 1e6), features=np.array(ai.FEATURES))


def test_years_never_overlap_and_the_test_comes_last():
    assert len(set.union(*map(set, SPANS))) == sum(map(len, SPANS))
    assert max(SPANS[0]) < min(SPANS[1]) and max(SPANS[1]) < min(SPANS[2])


def test_training_finds_a_known_pattern_and_is_repeatable(tmp_path):
    made_up_table(tmp_path / "t.npz")
    a, b = (ai.train(tmp_path / "t.npz", tmp_path / f"{k}.joblib", tmp_path / f"{k}.json") for k in "ab")
    assert a == b == json.loads((tmp_path / "a.json").read_text())
    assert a["average_precision_95_range"][0] > 1.5 * a["guessing"]
    assert a["predicted_per_million"] == pytest.approx(a["detected_per_million"], rel=0.5)
    assert sum(g["detections"] for g in a["calibration"]) == a["test_detections"]


def test_a_table_with_other_features_is_refused(tmp_path):
    np.savez(tmp_path / "t.npz", features=np.array(["temp_c"]))
    with pytest.raises(AssertionError, match="other features"):
        ai.train(tmp_path / "t.npz")


def test_saved_score_belongs_to_the_saved_table():
    s = ai.saved_score()
    with np.load(ai.TABLE) as z:
        assert np.isfinite(z["x"]).all() and list(z["features"]) == ai.FEATURES
        tested = np.isin(z["year"], SPANS[2])
        assert s["test_detections"] == (z["found"] & tested).sum() and s["train_detections"] == (z["found"] & np.isin(z["year"], SPANS[0])).sum()
    assert s["split"] == "by whole year" and "VIIRS" in s["labels"]
    # Better than guessing, with room to spare. Whether it beats the simple model is reported, not required.
    assert s["average_precision_95_range"][0] > s["guessing"]
    assert {"simple_average_precision", "gain_over_simple_95_range"} <= set(s)


def test_air_gets_cooler_and_damper_with_height():
    t, h, m = ai.air(33.0, 25.0, 1283.0, np.array([300.0, 1283.0, 2200.0]))
    assert t[1] == 33 and h[1] == pytest.approx(25)
    assert (np.diff(t) < 0).all() and (np.diff(h) > 0).all() and (np.diff(m) > 0).all()
    assert t[2] == pytest.approx(33 - 6.5 * 0.917, abs=0.01)
    assert ((0.02 < m) & (m < 0.12)).all()
    assert ai.air(20.0, 90.0, 0.0, 0.0)[2] > 0.15  # damp air, damp fuel


def test_prediction_reacts_the_right_way():
    snap = make_map(8)
    normal = ai.predict(snap, (5.0, 0.0))
    wet = ai.predict(snap, (5.0, 0.0), {"temp_c": 22.0, "humidity": 85.0, "dry_days": 0.0, "height_m": 1283.0})
    assert normal.shape == (N, N) and (normal[~snap.burnable] == 0).all()
    assert 0 <= normal.min() and normal.max() < 0.1
    assert normal.mean() > wet.mean()
