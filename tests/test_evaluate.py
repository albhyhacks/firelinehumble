"""Fixtures for the independent evaluator, tools/evaluate.py."""
import numpy as np
import pytest

from tools.evaluate import EvaluationError, Observed, Predicted, folds, gain_range, groups, score, score_all

GRID = ("EPSG:32629", 500000, 4500000, 100)


def square(r, c, size=4):
    a = np.zeros((64, 64), bool)
    a[r:r + size, c:c + size] = True
    return a


def observed(burned=None, **kw):
    start = square(10, 10, 1)
    base = dict(id="a", start=start, burned=start | (square(20, 20) if burned is None else burned),
                burnable=np.ones((64, 64), bool), minute=120, grid=GRID)
    return Observed(**{**base, **kw})


def predicted(chance=None, **kw):
    base = dict(id="a", chance=(square(20, 20) if chance is None else chance).astype(float), minute=120, grid=GRID,
                latest_input_min=0, mode="prospective")
    return Predicted(**{**base, **kw})


def test_exact_match():
    s = score(observed(), predicted())
    assert s["iou"] == s["precision"] == s["recall"] == s["average_precision"] == s["area_ratio"] == 1
    assert s["brier"] == 0 and s["new_cells"] == 16


def test_no_overlap():
    s = score(observed(), predicted(square(40, 40)))
    assert s["iou"] == s["precision"] == s["recall"] == 0 and s["area_ratio"] == 1


def test_a_shifted_mask_loses_exactly_the_shifted_cells():
    s = score(observed(), predicted(square(20, 21)))
    assert s["iou"] == pytest.approx(12 / 20) and s["precision"] == s["recall"] == pytest.approx(12 / 16)


def test_the_start_cells_never_count():
    assert score(observed(), predicted(square(20, 20) | square(10, 10, 1)))["iou"] == 1


def test_unknown_cells_count_neither_way():
    unknown = square(20, 20, 2)
    s = score(observed(unknown=unknown), predicted(square(20, 20) & ~unknown))
    assert s["iou"] == 1 and s["new_cells"] == 12 and s["unknown_cells"] == 4


def test_burned_ground_called_non_burnable_is_reported():
    burnable = np.ones((64, 64), bool)
    burnable[20, 20:24] = False
    s = score(observed(burnable=burnable), predicted(square(21, 20) & square(20, 20)))
    assert s["iou"] == 1 and s["excluded_new_cells"] == 4 and s["iou_counting_excluded"] == pytest.approx(12 / 16)


def test_zero_observed_growth_is_undefined_not_perfect():
    nothing = np.zeros((64, 64), bool)
    s = score(observed(nothing), predicted(nothing))
    assert s["iou"] is s["area_ratio"] is s["recall"] is s["average_precision"] is None
    assert score(observed(nothing), predicted())["iou"] == 0


@pytest.mark.parametrize("change, words", [
    ({"minute": 130}, "horizon"),
    ({"id": "b"}, "fire"),
    ({"grid": ("EPSG:32643", 500000, 4500000, 100)}, "grid"),
    ({"grid": ("EPSG:32629", 500100, 4500000, 100)}, "grid"),
    ({"latest_input_min": 60}, "after the forecast was issued"),
    ({"chance": np.full((64, 64), 1.5)}, "chance"),
    ({"chance": np.zeros((32, 32))}, "shape"),
])
def test_forecasts_that_cannot_be_compared_are_rejected(change, words):
    with pytest.raises(EvaluationError, match=words):
        score(observed(), predicted(**change))


def test_later_inputs_are_allowed_only_in_a_labelled_replay():
    assert score(observed(), predicted(latest_input_min=60, mode="replay"))["mode"] == "replay"


@pytest.mark.parametrize("forecasts", [[], [predicted(id="b")], [predicted(), predicted()]])
def test_the_two_sets_of_fires_must_match(forecasts):
    with pytest.raises(EvaluationError):
        score_all([observed()], forecasts)


def test_fires_on_overlapping_maps_share_a_group_and_a_fold():
    where = {"a": (0, 0), "b": (6000, 0), "c": (12000, 0), "d": (50000, 0), "e": (90000, 0)}
    g = groups(where, width=6400)
    assert g["a"] == g["b"] == g["c"] and len({g["a"], g["d"], g["e"]}) == 3
    f = folds(g, 3)
    assert f["a"] == f["b"] == f["c"] and set(f.values()) == {0, 1, 2}
    assert folds(g, 3) == f


def test_the_range_of_a_gain_redraws_whole_groups():
    names = ["a", "b", "c", "d"]
    one = dict(zip(names, [0, 0, 0, 0]))
    assert gain_range([0.5, 0.5, -0.5, -0.5], [one[n] for n in names]) == [0.0, 0.0]
    low, high = gain_range([0.5, 0.5, -0.5, -0.5], [0, 1, 2, 3])
    assert low < 0 < high
