"""Five packages from tools/make_messy.py. Their settings were written before the answers were opened."""
from pathlib import Path

import numpy as np
import pytest

from fireline import ai
from fireline.importer import load_outside
from fireline.snapshot import load

ROOT = Path(__file__).parent


@pytest.mark.parametrize("k", range(1, 6))
def test_blind_package_matches_its_answer(k):
    snap, _ = load_outside(ROOT / "messy" / str(k) / "import.yaml")
    with np.load(ROOT / "messy" / str(k) / "answer.npz") as a:
        good = ~a["touched"]  # gaps and spikes were filled from neighbours, the rest must match
        assert good.mean() > 0.95
        for name, off in (("elevation", 0.01), ("density", 1e-4), ("moisture", 1e-4)):
            assert np.abs(getattr(snap, name) - a[name])[good].max() < off, name
        assert (np.where(snap.burnable, snap.fuel, 0) == a["fuel"])[good].all()
        np.testing.assert_array_equal(snap.wind_time, a["wind_time"])
        np.testing.assert_allclose(snap.wind_uv, a["wind_uv"], atol=0.02)
        np.testing.assert_array_equal(snap.ignition, a["ignition"])
        for u, (r, c) in zip(snap.units, a["units"], strict=True):
            at = (u["row"], u["col"])
            assert at == (r, c) or a["fuel"][r, c] == 0 and max(abs(at[0] - r), abs(at[1] - c)) <= 3  # moved off water


def test_the_ooty_map_is_what_its_settings_say():
    snap, report = load_outside(ROOT.parent / "data" / "nilgiris" / "import.yaml")
    saved = load(ROOT.parent / "data" / "ooty.npz")
    for name in ("elevation", "fuel", "moisture", "wind_uv", "road_m"):
        np.testing.assert_array_equal(getattr(snap, name), getattr(saved, name))
    assert not report.warnings and snap.labels["elevation"] == "observed"
    assert {snap.labels["ignition"], snap.labels["units"]} == {"synthetic"}
    assert 2000 < snap.elevation.min() < snap.elevation.max() < 2640
    assert ai.predict(snap, snap.wind_uv[0]).max() < 0.01
