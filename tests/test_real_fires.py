import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from fireline.snapshot import load  # noqa: E402
from score_real_fires import judge  # noqa: E402

PARTS = {p: sorted(f for f in (ROOT / "data" / "real_fires" / p).glob("*.npz") if not f.stem.endswith("_mapped")) for p in ("tune", "test")}


def test_years_never_mix_and_seen_fires_stay_out_of_the_test():
    year = lambda f: int(re.search(r"_\d{4}(\d{4})(_\d)?$", f.stem)[1])  # Serta_15102017_2 is of 2017
    assert len(PARTS["tune"]) == 57 and len(PARTS["test"]) == 48
    assert max(map(year, PARTS["tune"])) <= 2021 < min(map(year, PARTS["test"]))
    assert not any(f.stem == "VilaReal_21082022" for f in PARTS["test"])


def test_tuning_fires_load_and_begin_inside_their_map():
    for f in PARTS["tune"]:
        snap = load(f)
        with np.load(f.with_name(f"{f.stem}_mapped.npz")) as z:
            assert z["burned"][0][tuple(snap.ignition.T)].all() and len(z["moisture"]) == len(z["moisture_time"])


def test_scores_of_known_cases():
    r, c = np.mgrid[:20, :20]
    far = np.hypot(r - 10, c - 10)
    use, real = far > 0, (far > 0) & (far <= 4)
    perfect = judge(real, real.astype(float), np.array([real.sum()]), far, use)
    assert perfect["average_precision"] == perfect["auc"] == perfect["overlap"] == perfect["area_ratio"] == 1 and perfect["brier"] == 0
    nothing = judge(real, np.zeros((20, 20)), np.array([0]), far, use)
    assert nothing["auc"] == 0.5 and nothing["overlap"] == nothing["recall"] == 0
    assert nothing["average_precision"] == pytest.approx(real[use].mean())
    assert nothing["average_precision_distance"] == pytest.approx(1)
