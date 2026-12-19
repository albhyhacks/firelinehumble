import numpy as np

from fireline.snapshot import ARRAYS, LAYERS
from fireline.synthetic import make_map


def test_same_seed_same_map_and_other_seed_differs():
    a, b, c = make_map(3), make_map(3), make_map(4)
    for name in ARRAYS:
        np.testing.assert_array_equal(getattr(a, name), getattr(b, name))
    assert a.units == b.units
    assert (a.elevation != c.elevation).any()


def test_every_dev_map_is_valid_and_varied():
    for seed in range(100):  # building a Snapshot validates it
        s = make_map(seed)
        assert set(np.unique(s.fuel[~s.blocked])) == {1, 2, 3, 4, 5}
        assert s.blocked.any()
        assert np.ptp(s.elevation) > 500
        assert len(np.unique(s.wind_uv, axis=0)) > 1
        assert len(s.units) == 4
        assert s.labels == {k: "synthetic" for k in LAYERS}
