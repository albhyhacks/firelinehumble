import csv
import json

import numpy as np
import pytest

from fireline.snapshot import save
from fireline.synthetic import make_map
from fireline.experiment import FIELDS, bootstrap, main, parse_seeds, run_seed, summarise


def row(seed, policy, ha, contained=None, **extra):
    return {"seed": seed, "policy": policy, "died_early": False, "burned_ha": ha, "contained_min": contained,
            "cells_cut": 0, "distance_km": 0, "prevented_ha": 0, "edge_reached": False, "overrun": 0, **extra}


def test_run_seed_metrics_are_consistent():
    plain, crews = run_seed(8, ("none", "nearest"))
    assert list(plain) == list(crews) == FIELDS
    assert plain["burned_ha"] == 278  # same fire as the Module 1 preview
    assert plain["prevented_ha"] == plain["cells_cut"] == 0  # idle crews may still walk out of danger
    assert crews["prevented_ha"] == plain["burned_ha"] - crews["burned_ha"]
    assert crews["cells_cut"] > 0 and crews["distance_km"] > 0


def test_summary_by_hand():
    rows = []
    for s in range(20):
        rows += [row(s, "none", 100.0), row(s, "nearest", float(s), 300 if s < 15 else None)]
    rows[1]["burned_ha"], rows[3]["burned_ha"] = 100.0, 150.0  # seed 0 ties, seed 1 loses
    out = summarise(rows)
    n = out["policies"]["nearest"]
    assert out["fires"] == 20
    assert (n["wins"], n["losses"], n["ties"]) == (18, 1, 1)
    assert n["mean_ha"] == np.mean([100, 150, *range(2, 20)])
    assert n["worst_tenth_ha"] == 125
    assert n["contained"] == 15
    assert n["mean_ha_uncontained"] == 17


def test_fires_that_die_early_are_left_out_for_every_policy():
    rows = [row(s, p, 10.0 * (s + 1), died_early=s == 0) for s in range(3) for p in ("none", "nearest")]
    out = summarise(rows)
    assert (out["fires"], out["died_early"]) == (2, 1)
    assert out["policies"]["none"]["mean_ha"] == 25


def test_test_seeds_are_locked():
    assert parse_seeds("0-2,7") == [0, 1, 2, 7]
    with pytest.raises(SystemExit, match="test seeds"):
        main(["--seeds", "998-1001"])


def test_parallel_run_saves_files_and_matches_serial(tmp_path):
    main(["--seeds", "1,8", "--out", str(tmp_path / "x")])
    with open(tmp_path / "x.csv") as f:
        saved = list(csv.DictReader(f))
    serial = run_seed(1, ("none", "nearest")) + run_seed(8, ("none", "nearest"))
    assert [{k: str(v) if v is not None else "" for k, v in r.items()} for r in serial] == saved
    assert json.loads((tmp_path / "x.json").read_text())["seeds"] == "1,8"


def test_bootstrap_range():
    assert bootstrap([5.0] * 20) == [5.0, 5.0]
    lo, hi = bootstrap(np.random.default_rng(1).normal(3, 2, 400))
    assert 2.6 < lo < 3 < hi < 3.4 and hi - lo == pytest.approx(4 * 2 / 20, rel=0.2)


def test_imported_map_runs(tmp_path):
    save(make_map(8), tmp_path / "m.npz")
    main(["--map", str(tmp_path / "m.npz"), "--seeds", "8", "--out", str(tmp_path / "x")])
    with open(tmp_path / "x.csv") as f:
        assert float(next(csv.DictReader(f))["burned_ha"]) == 278


def test_runs_without_git(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    main(["--seeds", "8", "--policies", "none", "--out", str(tmp_path / "x")])
    assert json.loads((tmp_path / "x.json").read_text())["commit"] == "unknown"
