from pathlib import Path

import numpy as np
import pytest

from fireline.terrain import sample

ROOT = Path(__file__).resolve().parents[1]
GRID = dict(xmin=682300, ymax=1265100, utm_zone=43)


def test_rejects_missing_pixels_and_partial_coverage():
    paths = sorted((ROOT / "tests/data").glob("dem_*.tif"))
    # Each DEM fixture has one explicit NoData pixel, across four encodings.
    for path in paths:
        with pytest.raises(ValueError, match="missing values"):
            sample(path, GRID, 64)
    with pytest.raises(ValueError, match="coverage"):
        sample(paths[0], dict(GRID, xmin=682600), 64)


def test_worldcover_and_dem_alignment():
    folder = ROOT / "data/nilgiris"
    cover = sample(folder / "landcover.tif", GRID, 640)
    heights = sample(folder / "elevation.tif", GRID, 225, vertices=True)
    with np.load(ROOT / "data/ooty.npz") as snap:
        np.testing.assert_allclose(sample(folder / "layers.tif", GRID, 64), snap["density"])
        # A visual surface sampled at cell centres should follow the imported terrain.
        centres = sample(folder / "elevation.tif", GRID, 64)
        assert np.corrcoef(centres.ravel(), snap["elevation"].ravel())[0,1] > .99
    assert heights.min() > 1900 and heights.max() < 2700
    assert {10, 50, 80} <= set(np.unique(cover))
