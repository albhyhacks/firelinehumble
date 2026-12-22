import numpy as np
from tools import arrival51, sim2


def run(f, k, readings=None):
    return arrival51.run(f["readings"] if readings is None else readings, k, f["ignition"], f["burnable"], f["fuel"], f["elevation"], f["wind_u"], f["wind_v"], seed=k)


def test_valid_and_repeatable():
    f = sim2.make(100, "X")
    a, b = run(f, 30), run(f, 30)
    assert np.allclose(a["affected"], b["affected"])
    assert a["affected"].min() >= 0 and a["affected"].max() <= 1 and (a["new60"] + a["affected"]).max() <= 1.0001


def test_inverted_source_is_flagged():
    f = sim2.make(100, "X")
    r = f["readings"]
    bad = sorted(r["source_id"].unique())[1]
    inv = r.assign(value=np.where(r["source_id"] == bad, 1 - r["value"], r["value"]))
    flags = run(f, 42, inv)["flipped"]
    assert flags[bad] > 0.5 and all(v < 0.5 for k, v in flags.items() if k != bad)


def test_base_world_unchanged_by_conditions():
    a, b = sim2.make(1005), sim2.make(1005, "base")
    assert np.array_equal(a["arrival"], b["arrival"], equal_nan=True) and len(a["readings"]) == len(b["readings"])


def test_no_organiser_truth_in_v51_files():
    from pathlib import Path
    for name in ("arrival51.py", "m51_eval.py", "m51_stress.py"):
        text = (Path(__file__).parent.parent / "tools" / name).read_text()
        assert "PS1_THE_BLACKOUT" not in text and "holdout" not in text.lower()
