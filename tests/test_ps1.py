"""The organiser-data adapter: what counts as arrived, and what counts as a bad reading."""
import numpy as np
import pandas as pd

from tools import ps1


def test_a_reading_that_has_not_arrived_changes_nothing():
    rows = [("A", 100, 3, 3, .9, 1.0), ("A", 101, 8, 30, .9, 1.0)]
    t = pd.DataFrame(rows, columns=["scenario_id", "cell", "event_step", "available_step", "value", "quality_hint"])
    early = ps1.cell_features(t.iloc[:1], "A", 10, 0)
    np.testing.assert_array_equal(ps1.cell_features(t, "A", 10, 0), early)
    assert not np.array_equal(ps1.cell_features(t, "A", 30, 0)[101], early[101])


def test_wind_units_and_impossible_values():
    out = ps1.speed_ms(np.array([36.0, 10.0, -999.0, 342.0]), np.array(["km/h", "m/s", "m/s", "m/s"]))
    np.testing.assert_allclose(out[:2], [10.0, 10.0])
    assert np.isnan(out[2:]).all()


def test_spread_needs_a_burning_neighbour_and_goes_with_the_offset():
    none, one = np.zeros((64, 64)), np.zeros((64, 64))
    one[10, 10] = 1
    steps = [((0, 1), np.ones((64, 64)))]                      # only eastwards, certain
    assert not ps1.spread(none, none, steps, np.ones((64, 64), bool))[6].any()
    made = ps1.spread(one, one, steps, np.ones((64, 64), bool))
    assert np.flatnonzero(made[3][10]).tolist() == [11, 12, 13] and made[3].sum() == 3 and made[6].sum() == 6
