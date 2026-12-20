"""Build many real Portuguese fires for tuning and one final test, once, online: python tools/get_real_set.py L2.shp

L2.shp is L2_FireBehavior/PT-FireProg_v2.0_L2.shp from doi 10.5281/zenodo.16279793. The rule is in PLAN.md, 7.6.
Writes data/real_fires/tune (2015 to 2021) and data/real_fires/test (2022 to 2024). Needs the packages of get_real_fires.py.
"""
import re
import sys
import warnings
from collections import Counter
from datetime import datetime
from pathlib import Path

import shapefile
from shapely.geometry import LinearRing, Polygon
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).parent))
from get_real_fires import CELL, ROOT, build  # noqa: E402
from fireline.snapshot import N  # noqa: E402

LAST_TUNE_YEAR, USED = 2021, {"VilaReal_21082022"}  # already scored, so it cannot be in the final test
HOURS, SMALLEST, QUALITY, MARGIN = (1, 14), 10, 2, 500  # window length, new burned cells, confidence flag, metres to the map edge


def outline(s):
    """The shape from its rings: clockwise ones are filled, the others are holes. Rings without area are dropped."""
    ends = [*s.shape.parts[1:], len(s.shape.points)]
    rings = [LinearRing(s.shape.points[a:b]) for a, b in zip(s.shape.parts, ends) if b - a >= 4]
    rings = [(r.is_ccw, Polygon(r).buffer(0)) for r in rings if Polygon(r).area > 0]
    return unary_union([p for hole, p in rings if not hole]) - unary_union([p for hole, p in rings if hole])


def window(rows):
    """First mapped window: its start shapes, burned shapes, start and end. Or the reason there is none."""
    spread = [(r, g) for r, g in rows if r["type"] == "p" and r["inidoy"] > 0 and r["zp_link"] > 0]
    if not spread:
        return "no dated spread"
    if rows[0][0]["qc"] < QUALITY:
        return "low confidence"
    begin = min(r["sdate"] for r, _ in spread)
    spread = [(r, g) for r, g in spread if r["sdate"] == begin]
    end = min(r["edate"] for r, _ in spread)
    links = {r["zp_link"] for r, _ in spread}
    first = [g for r, g in rows if r["type"] == "z" and r["sdate"] == begin and r["zp_link"] in links]
    if not first:
        return "no mapped start"
    hours = (datetime.fromisoformat(end) - datetime.fromisoformat(begin)).total_seconds() / 3600
    if not HOURS[0] <= hours <= HOURS[1]:
        return "window too short or long"
    burned = [g for r, g in spread if r["edate"] == end]
    boxes = [g.bounds for g in first + burned]
    if max(max(b[k + 2] for b in boxes) - min(b[k] for b in boxes) for k in (0, 1)) > N * CELL - 2 * MARGIN:
        return "larger than the map"
    return first, burned, begin, end


def main(path):
    warnings.filterwarnings("ignore")
    fires, count = {}, Counter()
    for s in shapefile.Reader(path).iterShapeRecords():
        fires.setdefault(s.record["fname"], []).append((s.record.as_dict(), outline(s)))
    for name, rows in sorted(fires.items()):
        if not re.fullmatch(r"\w+", name):  # it becomes a file name, and comes from a downloaded file
            raise ValueError(f"bad fire name {name!r}")
        year = int(rows[0][0]["year"])
        part = "tune" if year <= LAST_TUNE_YEAR else "test"
        found = "already scored" if name in USED else window(rows)
        if not isinstance(found, str):
            first, burned, begin, end = found
            out = ROOT / "data" / "real_fires" / part
            if (out / f"{name}_sources.json").exists():
                count[part, "kept"] += 1
                continue
            real, start = build(name, first, [burned], begin, [end], out, 2012 if year < 2018 else 2018, hourly=True)  # land cover from before the fire
            found = "kept"
            if not start.any() or (real[0] & ~start).sum() < SMALLEST:
                for end_of_name in (".npz", "_mapped.npz", "_sources.json"):
                    (out / (name + end_of_name)).unlink()
                found = "too small"
        count[part, found] += 1
        print(part, name, found, flush=True)
    for k, v in sorted(count.items()):
        print(*k, v)


if __name__ == "__main__":
    main(sys.argv[1])
