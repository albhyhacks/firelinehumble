import numpy as np
import pandas as pd
from tools import arrival53, forecast53

N = 64


def test_geodesic_distance_goes_around_a_barrier():
    ok = np.ones((N, N), bool)
    ok[:, 30] = False
    ok[0, 30] = True                                   # one gap at the top
    src = np.zeros((N, N), bool)
    src[32, 28] = True
    d = forecast53.geodesic(src.ravel(), ok.ravel()).reshape(N, N)
    assert d[32, 27] < 3 and d[32, 32] > 40 and np.isinf(d[32, 30])


def test_head_is_a_valid_chance_zero_on_affected_and_barriers():
    burnable = np.ones((N, N), bool)
    burnable[:, 40] = False
    aff = np.zeros((N, N))
    aff[30:34, 30:34] = 1
    p30, p60 = forecast53.head(aff, burnable, 0.5)
    assert 0 <= p60.min() and p60.max() <= 1 and (p60 >= p30 - 1e-9).all() and p60[aff > 0].max() == 0 and p60[:, 40].max() == 0


def test_expansion_does_not_squeeze_through_a_diagonal_barrier_corner():
    burnable = np.ones((N, N), bool)
    burnable[10, 11] = False                           # a barrier cell diagonal to the hot pair
    d = pd.DataFrame({"scenario_id": "S", "source_id": "A", "cell": [10 * N + 10, 10 * N + 9, 9 * N + 10], "event_step": 10, "available_step": 10, "value": 0.9, "quality": 1.0})
    made = {"affected": np.zeros((N, N)), "flipped": {}, "new30": np.full((N, N), 0.1), "new60": np.full((N, N), 0.2), "burning": np.zeros((N, N))}
    f = arrival53.fuse(made, d, 20, burnable.ravel(), min_hot=2, gate=0.0, strong=3)
    assert f["affected"][10, 10] >= 0.9 and f["affected"][10, 11] == 0 and f["affected"].max() <= 1 and f["new60"].max() <= 1


def test_no_organiser_truth_in_v53_files():
    from pathlib import Path
    for name in ("arrival53.py", "forecast53.py", "m53_eval.py", "m53_stress.py", "m53_dev.py", "m53_dev2.py", "diag_cov.py"):
        text = (Path(__file__).parent.parent / "tools" / name).read_text()
        assert "PS1_THE_BLACKOUT" not in text and "holdout" not in text.lower()
