"""Check the saved organiser-format predictions and their hashes, without reading any truth.

    PYTHONPATH=. python tools/verify_predictions.py      needs the organiser package (its checkpoints and terrain)
"""
import json
import zipfile
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

from tools import ps1

ROOT = Path(__file__).parent.parent
EVIDENCE = ROOT / "docs" / "tracks" / "evidence"
CHANCES = ["burning_now", "affected_now", "new_affected_3", "new_affected_6"]


def files():
    """(label, path, recorded hash)."""
    manifest = json.loads((EVIDENCE / "PS1v3" / "manifest.json").read_text())
    for name, digest in manifest["predictions_sha256"].items():
        yield f"v3 {name}", ROOT / "datasets" / "processed" / "ps1v3" / f"predictions_{name}.csv", digest
    frozen = json.loads((EVIDENCE / "STATE" / "frozen.json").read_text())
    yield "v4 front velocity (experimental)", ROOT / "datasets" / "processed" / "state" / "predictions.csv", frozen["v4_predictions_sha256"]


def check(p, checkpoints, burnable):
    """Returns the figures that are not zero in a sound file."""
    cells = [f"C{i:04d}" for i in range(ps1.N * ps1.N)]
    assert list(p.columns) == ["scenario_id", "cutoff_step", "cell_id", *CHANCES, "burnable"], "columns"
    assert set(zip(p["scenario_id"], p["cutoff_step"])) == checkpoints and len(p) == len(checkpoints) * len(cells), "checkpoints"
    for _, g in p.groupby(["scenario_id", "cutoff_step"]):
        assert list(g["cell_id"]) == cells, "cell ids"
        assert (g["burnable"].to_numpy() == burnable).all(), "burnable differs from the terrain"
    v = p[CHANCES].to_numpy()
    assert np.isfinite(v).all() and v.min() >= 0 and v.max() <= 1, "outside 0-1"
    b, a, n3, n6 = v.T
    rounding = 2e-4
    return {"burning_above_affected": int((b > a + rounding).sum()), "30_min_above_60_min": int((n3 > n6 + rounding).sum()),
            "affected_plus_new_above_1": int((a + n6 > 1 + rounding).sum()),
            "chance_on_unburnable": int(((v.max(1) > 0) & (p["burnable"].to_numpy() == 0)).sum())}


def main():
    with zipfile.ZipFile(ps1.PACKAGE) as z:
        cuts = pd.read_csv(z.open("checkpoints.csv"))
        burnable = ps1.terrain(z)["burnable"].ravel().astype(int)
    checkpoints = {(r.scenario_id, r.cutoff_step) for r in cuts.itertuples()}
    report = {}
    for label, path, digest in files():
        assert sha256(path.read_bytes()).hexdigest() == digest, f"{label}: hash differs from the record"
        p = pd.read_csv(path)
        report[label] = {"sha256": digest, "rows": len(p), "checkpoints": len(checkpoints), **check(p, checkpoints, burnable)}
        print(label, report[label])
    (EVIDENCE / "STATE" / "predictions_check.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
