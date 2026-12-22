"""The combination step of P4."""
import numpy as np
import pytest

pytest.importorskip("rasterio", reason="the research environment")
from tools.p4 import shift  # noqa: E402


def test_shifted_chances_add_up_to_the_expected_area_and_keep_their_order():
    q = np.random.default_rng(0).random(500) * 0.3
    for total in (1.0, 40.0, 400.0):
        out = shift(q, total)
        assert abs(out.sum() - total) < 1e-6 * total
        assert (np.diff(out[np.argsort(q)]) >= 0).all() and out.min() >= 0 and out.max() <= 1
