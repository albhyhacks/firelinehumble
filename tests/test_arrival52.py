import numpy as np
import pandas as pd
from tools import arrival52

N = 64


def packets(cells, value, step=10):
    return pd.DataFrame({"scenario_id": "S", "source_id": "A", "cell": cells, "event_step": step, "available_step": step, "value": value, "quality": 1.0})


def test_isolated_hot_cell_is_not_evidence_but_a_pair_is():
    burnable = np.ones((N, N), bool)
    lone = arrival52.hot_cells(packets([100], 0.9), 20, {})
    assert not arrival52.evidence(lone, burnable).any()
    pair = arrival52.hot_cells(packets([100, 101], 0.9), 20, {})
    assert arrival52.evidence(pair, burnable)[100 // N, 100 % N]


def test_evidence_stays_on_burnable_cells():
    burnable = np.ones((N, N), bool)
    burnable[:, 40:] = False
    hot = arrival52.hot_cells(packets([39, 38, 37], 0.9), 20, {})
    assert not (arrival52.evidence(hot, burnable) & ~burnable).any()


def test_flipped_source_reads_low_values_as_hot_and_late_packets_are_ignored():
    d = packets([100, 101], 0.1)
    assert not arrival52.hot_cells(d, 20, {}).any()
    assert arrival52.hot_cells(d, 20, {"A": 1.0}).sum() == 2
    assert not arrival52.hot_cells(d.assign(available_step=30, value=0.9), 20, {}).any()


def test_fusion_never_lowers_a_chance_and_keeps_probabilities_valid():
    made = {"affected": np.random.default_rng(0).random((N, N)) * 0.3, "burning": np.zeros((N, N)), "new30": np.full((N, N), 0.1), "new60": np.full((N, N), 0.2), "flipped": {}}
    f = arrival52.fuse(made, packets([100, 101, 102, 164, 165], 0.9), 20, np.ones((N, N), bool))
    assert (f["affected"] >= made["affected"]).all() and f["affected"].max() <= 1 and f["new60"].min() >= 0 and f["new60"].max() <= 1


def test_no_organiser_truth_in_v52_files():
    from pathlib import Path
    for name in ("arrival52.py", "m52_eval.py", "m52_stress.py", "diag_v52.py"):
        text = (Path(__file__).parent.parent / "tools" / name).read_text()
        assert "PS1_THE_BLACKOUT" not in text and "holdout" not in text.lower()
