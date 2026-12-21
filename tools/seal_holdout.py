"""Name the fires nobody has scored, before their maps are used: python tools/seal_holdout.py

Writes docs/tracks/holdout.json once. Sealed fires are not used to choose features, models or settings, and are scored
once, after a candidate has been frozen and committed.
"""
import json
from pathlib import Path

import shapefile

ROOT = Path(__file__).parent.parent
L2 = ROOT / "datasets" / "raw" / "pt_firesprd_v2" / "x" / "L2_FireBehavior" / "PT-FireProg_v2.0_L2.shp"
OUT = ROOT / "docs" / "tracks" / "holdout.json"

if __name__ == "__main__":
    assert not OUT.exists(), "the holdout is sealed"
    every = {r["fname"] for r in shapefile.Reader(str(L2), encoding="latin1").records()}
    seen = {p.name.removesuffix("_sources.json") for p in (ROOT / "data" / "real_fires").glob("*/*_sources.json")}
    seen |= {"Monchique_03082018", "VilaReal_21082022"}  # replayed since the first real-fire check
    assert seen <= every, seen - every
    OUT.write_text(json.dumps({"rule": "every PT-FireSprd v2.0 fire whose map was never scored by this project",
                               "sealed": sorted(every - seen), "development": sorted(seen)}, indent=1))
    print(len(every), "fires:", len(seen), "development,", len(every - seen), "sealed")
