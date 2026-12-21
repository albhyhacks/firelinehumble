"""The forecasting task may not see past its issue time."""
import numpy as np
import pytest

pytest.importorskip("rasterio", reason="the research environment of tools/build_progressions.py")
from tools import benchmark, progression as P  # noqa: E402
from tools.benchmark import measure, purge  # noqa: E402


def made_fire(seed=0):
    rng = np.random.default_rng(seed)
    arrival = np.full((60, 60), np.inf, np.float32)
    after = arrival.copy()
    for k, (t, before) in enumerate(((0.0, np.nan), (60.0, 0.0), (180.0, 60.0), (300.0, 180.0))):
        part = (slice(28 - 2 * k, 32 + 2 * k), slice(28 - 2 * k, 32 + 3 * k))
        new = arrival[part] == np.inf
        arrival[part][new], after[part][new] = t, before
    hours = np.arange(-48, 48) * 60.0
    wx = {f"wx_{k}": rng.uniform(1, 9, len(hours)).astype(np.float32)
          for k in ("temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m", "wind_direction_10m",
                    "wind_gusts_10m")}
    return {"arrival": arrival, "after": after, "elevation": rng.uniform(0, 100, (60, 60)), "fuel": np.full((60, 60), 2),
            "density": np.full((60, 60), 0.75), "times": [0.0, 60.0, 180.0, 300.0], "t0": "2020-08-01 12:30",
            "weather_height_m": 100.0, "wx_min": hours, **wx}


def rows(fire, i, h=2.0):
    known = P.state(fire, i)
    cells, far, near = P.candidates(fire, known, h)
    return P.features(fire, h, cells, far, near, known, P.weather(fire, known["t"])), cells, known


def test_candidates_and_features_ignore_everything_after_the_issue_time():
    fire = made_fire()
    x, cells, _ = rows(fire, 1)
    other = made_fire()
    later = other["arrival"] > 60
    other["arrival"][later] = np.where(np.random.default_rng(1).random(int(later.sum())) < 0.5, np.inf, 999.0)
    other["arrival"][:25, :25] = np.where(other["arrival"][:25, :25] > 60, np.nan, other["arrival"][:25, :25])
    other["times"] = [0.0, 60.0, 77.0]
    for name in other:
        if name.startswith("wx_") and name != "wx_min":
            other[name] = np.where(other["wx_min"] > 60, 99.0, other[name]).astype(np.float32)
    y, again, _ = rows(other, 1)
    assert np.array_equal(cells, again) and np.array_equal(x, y, equal_nan=True)
    assert x.shape[1] == len(P.FEATURES)


def test_unknown_cells_get_a_forecast_and_are_left_out_of_the_score_only():
    fire = made_fire()
    fire["arrival"][20, 20] = np.nan
    x, cells, known = rows(fire, 1)
    judged, y, missed = P.outcome(fire, 180.0, cells, known["burned"])
    assert cells[20, 20] and len(x) == len(judged) == cells.sum() and judged.sum() == len(y) == len(x) - 1 and missed == 0


def test_fixed_horizons_keep_quiet_cases_and_drop_ambiguous_ones():
    fire = made_fire()
    cases = P.forecast_cases(fire)
    assert (3, 6.0) in cases        # after the last map: nothing more burns
    assert (0, 1.0) in cases        # a map lands exactly at t + h
    assert (1, 1.0) not in cases    # t + h falls inside a progression: who burned by then is not known
    known = P.state(fire, 3)
    judged, y, missed = P.outcome(fire, known["t"] + 360, P.candidates(fire, known, 6.0)[0], known["burned"])
    assert y.sum() == 0 and missed == 0


def test_a_perfect_forecast_scores_one_a_missed_cell_counts_and_quiet_cases_have_no_iou():
    y = np.array([True, True, False, False])
    assert measure(y.astype(float), y, 0)["iou"].max() == 1
    assert measure(y.astype(float), y, 2)["iou"].max() == 0.5
    assert np.isnan(measure(y.astype(float), y & False, 0)["iou"]).all()


def test_training_fires_near_a_test_fire_by_date_or_distance_are_removed():
    where = {n: {"day": day, "x": x, "y": 0.0} for n, day, x in (("a", 100, 0), ("same_day", 101, 90e3), ("near", 500, 5e3),
                                                               ("far", 500, 90e3))}
    assert purge(where, {"a"}, set(where), 10) == {"far"}


def test_a_growth_benchmark_by_another_name_still_holds_only_growth_cases(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "load", lambda name: made_fire())
    monkeypatch.setattr(benchmark, "CACHE", tmp_path)
    (tmp_path / "G_sealed").mkdir()
    cases = benchmark.cache_one(("made", "G_sealed"))
    assert [c["h"] for c in cases] == [1.0, 2.0, 2.0]     # the map intervals, not the fixed horizons


def test_sealed_fires_are_not_development_fires():
    assert not set(P.names()) & set(P.names(sealed=True))
