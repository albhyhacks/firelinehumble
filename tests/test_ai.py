import json

import numpy as np
import pytest

from fireline import CONFIG, ai
from fireline.synthetic import make_map


def test_years_never_overlap_and_demo_maps_are_unseen(monkeypatch):
    spans = [set(range(a, b + 1)) for a, b in CONFIG["ai"]["years"].values()]
    assert sum(map(len, spans)) == len(set.union(*spans))
    used = []
    monkeypatch.setattr(ai, "make_map", lambda s: used.append(s) or make_map(s))
    monkeypatch.setitem(ai.C, "days_per_year", 1)
    for year in range(2012, 2024):
        ai.make_year(year)
    assert not set(used) & {s["seed"] for s in CONFIG["demo"]["scenarios"]} and max(used) < 1000
    by_year = [set(used[k:k + 6]) for k in range(0, len(used), 6)]
    assert not set.union(*by_year[:8]) & set.union(*by_year[8:])  # test years use other maps too


def test_unlabelled_cells_keep_their_full_weight(monkeypatch):
    monkeypatch.setitem(ai.C, "days_per_year", 4)
    x, y, w, fire = ai.make_year(2012)
    assert set(np.unique(w[~y])) == {1 / CONFIG["ai"]["keep_unlabelled"]} and set(np.unique(w[y])) <= {1}
    cells = 4 * 6 * 4096 * (1 - CONFIG["ai"]["cloud_share"])
    assert 0.85 * cells < w.sum() < 1.02 * cells  # clouded and unburnable cells are left out, not called safe
    assert (fire | ~y).all()


def test_saved_score_beats_the_simple_model_and_is_calibrated():
    s = ai.saved_score()
    assert s["labels"] == "synthetic only" and s["split"] == "by whole year"
    assert s["average_precision"] > s["logistic_average_precision"] > s["detected_share"]
    assert s["predicted_share"] == pytest.approx(s["detected_share"], rel=0.35)
    assert sum(c["detections"] for c in s["calibration"]) == s["test_detections"]


def test_prediction_reacts_the_right_way():
    snap = make_map(8)
    normal = ai.predict(snap, (5.0, 0.0))
    wet = ai.predict(snap, (5.0, 0.0), {"temp_c": 18.0, "humidity": 95.0, "dry_days": 0.0})
    assert normal.shape == (64, 64) and (normal[~snap.burnable] == 0).all()
    assert 0 <= normal.min() and normal.max() < 0.1
    assert normal.mean() > 3 * wet.mean()
    near, far = snap.road_m < 300, snap.road_m > 1500
    assert normal[near & snap.burnable].mean() > normal[far & snap.burnable].mean()


def test_training_is_repeatable(tmp_path, monkeypatch):
    monkeypatch.setitem(ai.C, "days_per_year", 12)
    a, b = (ai.train(tmp_path / f"{k}.joblib", tmp_path / f"{k}.json") for k in "ab")
    assert a == b == json.loads((tmp_path / "a.json").read_text())
    ai._load.cache_clear()
