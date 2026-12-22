"""The fire-history features of the risk model may not move when later fires change."""
import numpy as np

from fireline.ai_region import C, past_fires, recent_fires


def fires(rng, n, years, days):
    return {"x": rng.uniform(0, 5000, n), "y": rng.uniform(0, 5000, n),
            "year": rng.integers(*years, n), "t": rng.uniform(*days, n)}


def joined(a, b):
    return {k: np.r_[a[k], b[k]] for k in a}


def test_past_fire_density_uses_earlier_years_only():
    rng = np.random.default_rng(0)
    x, y, year = rng.uniform(0, 5000, 20), rng.uniform(0, 5000, 20), np.full(20, 2018)
    before = fires(rng, 200, (C["first_year"], 2018), (0, 1))
    later = fires(rng, 200, (2018, 2026), (0, 1))  # the same year counts as later
    np.testing.assert_array_equal(past_fires(x, y, year, before, 3), past_fires(x, y, year, joined(before, later), 3))
    assert past_fires(x, y, year, before, 3).max() > 0


def test_recent_fires_stop_some_days_before():
    rng = np.random.default_rng(0)
    x, y, day = rng.uniform(0, 5000, 20), rng.uniform(0, 5000, 20), np.full(20, 1000)
    old = fires(rng, 100, (2018, 2019), (960, 997))
    new = fires(rng, 100, (2018, 2019), (1000 - C["recent_days"][0] + 1, 1100))
    for km in (None, 5):
        np.testing.assert_array_equal(recent_fires(x, y, day, old, km), recent_fires(x, y, day, joined(old, new), km))
        assert recent_fires(x, y, day, old, km).max() > 0
