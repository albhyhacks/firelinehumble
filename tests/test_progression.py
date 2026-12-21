"""The forecasting task may not see past its issue time."""
import numpy as np
import pytest

pytest.importorskip("rasterio", reason="the research environment of tools/build_progressions.py")
from tools import progression as P  # noqa: E402
from tools.benchmark import measure  # noqa: E402


def made_fire(seed=0):
    rng = np.random.default_rng(seed)
    arrival = np.full((60, 60), np.inf, np.float32)
    for k, t in enumerate((0.0, 60.0, 180.0, 300.0)):
        arrival[28 - 2 * k: 32 + 2 * k, 28 - 2 * k: 32 + 3 * k][arrival[28 - 2 * k: 32 + 2 * k, 28 - 2 * k: 32 + 3 * k] == np.inf] = t
    hours = np.arange(-48, 48) * 60.0
    wx = {f"wx_{k}": rng.uniform(1, 9, len(hours)).astype(np.float32)
          for k in ("temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m", "wind_direction_10m",
                    "wind_gusts_10m")}
    return {"arrival": arrival, "elevation": rng.uniform(0, 100, (60, 60)), "fuel": np.full((60, 60), 2),
            "density": np.full((60, 60), 0.75), "times": [0.0, 60.0, 180.0, 300.0], "t0": "2020-08-01 12:30",
            "weather_height_m": 100.0, "wx_min": hours, **wx}


def rows(fire, i, h=2.0):
    known = P.state(fire, i)
    scored, far, near = P.zone(fire, known, h)
    wx = P.weather(fire, known["t"])
    return P.features(fire, i, h, scored, far, near, known, wx), scored


def test_features_ignore_everything_after_the_issue_time():
    fire = made_fire()
    x, scored = rows(fire, 1)
    other = made_fire()
    later = other["arrival"] > 60
    other["arrival"][later] = np.where(np.random.default_rng(1).random(int(later.sum())) < 0.5, np.inf, 999.0)
    other["arrival"][:5, :5] = np.nan
    for name in other:
        if name.startswith("wx_") and name != "wx_min":
            other[name] = np.where(other["wx_min"] > 60, 99.0, other[name]).astype(np.float32)
    y, again = rows(other, 1)
    assert np.array_equal(scored, again) and np.array_equal(x, y, equal_nan=True)
    assert x.shape[1] == len(P.FEATURES)


def test_cells_burned_at_an_unknown_time_are_not_scored():
    fire = made_fire()
    fire["arrival"][20, 20] = np.nan
    known = P.state(fire, 1)
    scored = P.zone(fire, known, 2.0)[0]
    cells, y, missed = P.truth(fire, 1, scored, known["burned"])
    assert scored[20, 20] and not cells[20, 20] and len(y) == cells.sum() and missed == 0


def test_a_perfect_forecast_scores_one_and_a_missed_cell_counts():
    y = np.array([True, True, False, False])
    assert measure(y.astype(float), y, 0)["iou"].max() == 1
    assert measure(y.astype(float), y, 2)["iou"].max() == 0.5


def test_sealed_fires_are_not_development_fires():
    assert not set(P.names()) & set(P.names(sealed=True))
