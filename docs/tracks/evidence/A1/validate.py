"""A1: checks on the development fires. Writes per_fire.csv and summary.json beside this file.

Run from the repository root: PYTHONPATH=.:<folder with rasterio> python docs/tracks/evidence/A1/validate.py
The rasterisation check needs rasterio and is skipped, and said to be skipped, without it.
"""
import collections
import csv
import json
import struct
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
from scipy.ndimage import label

HERE = Path(__file__).parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from tools.evaluate import fire, paths, sources  # noqa: E402

split = json.loads((ROOT / "docs" / "tracks" / "splits.json").read_text())["fires"]
edge = lambda a: bool(a[0].any() or a[-1].any() or a[:, 0].any() or a[:, -1].any())

rows = []
for p in paths():
    snap, obs = fire(p)
    meta = sources(p)
    t = lambda s: datetime.fromisoformat(s)
    new = obs.burned & ~obs.start
    usable = obs.burnable | obs.start
    blob, _ = label(obs.burnable | obs.start, structure=np.ones((3, 3)))
    reached = np.isin(blob, np.unique(blob[obs.start]))
    hour_wind = snap.wind_time[snap.wind_time <= obs.minute]
    rows.append({"name": p.stem, **split[p.stem], "minutes": obs.minute,
                 "minutes_match_sources": int((t(meta["maps"][0]) - t(meta["start"])).total_seconds() / 60) == obs.minute,
                 "start_inside_burned": bool((obs.burned | ~obs.start).all()), "on_edge": edge(obs.burned),
                 "new_cells": int(new.sum()), "new_on_non_burnable": int((new & ~obs.burnable).sum()),
                 "new_disconnected": int((new & obs.burnable & ~reached).sum()), "start_cells": int(obs.start.sum()),
                 "moisture_mean": round(float(snap.moisture[obs.burned].mean()), 4),
                 "newest_wind_used_min": float(hour_wind.max())})

with open(HERE / "per_fire.csv", "w", newline="") as f:
    out = csv.DictWriter(f, rows[0])
    out.writeheader()
    out.writerows(rows)


def records(shp):
    """Each polygon of a shapefile as its rings, with the text of its `date_hour` field."""
    data, rings, at = shp.read_bytes(), [], 100
    while at < len(data):
        length = struct.unpack(">i", data[at + 4:at + 8])[0] * 2
        body = data[at + 8:at + 8 + length]
        at += 8 + length
        kind = struct.unpack("<i", body[:4])[0]
        if kind == 0:
            rings.append([])
            continue
        assert kind in (5, 15, 25), f"not a polygon: {kind}"
        n_parts, n_points = struct.unpack("<ii", body[36:44])
        parts = [*struct.unpack(f"<{n_parts}i", body[44:44 + 4 * n_parts]), n_points]
        xy = np.frombuffer(body, "<f8", 2 * n_points, 44 + 4 * n_parts).reshape(-1, 2)
        rings.append([xy[a:b].tolist() for a, b in zip(parts, parts[1:]) if b - a >= 4])
    dbf = shp.with_suffix(".dbf").read_bytes()
    count, head, size = struct.unpack("<IHH", dbf[4:12])
    fields, offset = {}, 1
    for i in range(32, head - 1, 32):
        name = dbf[i:i + 11].split(b"\0")[0].decode("latin1")
        fields[name] = (offset, dbf[i + 16])
        offset += dbf[i + 16]
    a, w = fields["date_hour"]
    when = [dbf[head + k * size + a:head + k * size + a + w].decode("latin1").strip() for k in range(count)]
    return list(zip(when, rings))


def raster_check():
    try:
        from rasterio.features import rasterize
        from rasterio.transform import from_origin
        from rasterio.warp import transform_geom
    except ImportError:
        return {"status": "SKIPPED: rasterio not importable"}
    out = []
    samples = ROOT / "datasets" / "scenarios" / "physics_validation" / "pt_firesprd" / "samples" / "L1_FireProgressions"
    dev = {p.stem: p for p in paths()}
    for folder in sorted(samples.glob("*/*")):
        if folder.name not in dev:
            out.append({"fire": folder.name, "status": "not a development fire"})
            continue
        path = dev[folder.name]
        _, obs = fire(path)
        meta = sources(path)
        shp = next(folder.glob("*.shp"))
        crs = shp.with_suffix(".prj").read_text()
        grid = from_origin(meta["x0"], meta["y1"], 100, 100)
        shapes = records(shp)
        def key(s):  # some outlines say "uncertain" where the others give a time
            try:
                return datetime.fromisoformat(s.replace("/", "-"))
            except ValueError:
                return None

        def draw(when, touch):
            g = [transform_geom(crs, meta["crs"], {"type": "Polygon", "coordinates": r}) for d, r in shapes if r and key(d) is not None and key(d) == key(when)]
            return (rasterize(g, (64, 64), transform=grid, all_touched=touch).astype(bool) if g else None), len(g)

        results = {}
        for name, start_touch, end_touch in (("as_built", True, False), ("both_centre", False, False), ("both_touch", True, True)):
            start, ns = draw(meta["start"], start_touch)
            end, ne = draw(meta["maps"][0], end_touch)
            if start is None or end is None:
                results = None
                break
            start &= obs.burnable
            results[name] = {"start_cells": int(start.sum()), "new_cells": int(((end | start) & ~start & obs.burnable).sum()),
                             "polygons": [ns, ne]}
        if results is None:
            times = sorted({d for d, _ in shapes})
            out.append({"fire": folder.name, "status": "no outline at the stored times in this L1 file", "stored": [meta["start"], meta["maps"][0]], "l1_times": times[:12]})
            continue
        stored = int((obs.burned & ~obs.start & obs.burnable).sum())
        out.append({"fire": folder.name, "status": "measured", "stored_new_cells": stored, **results,
                    "change_if_both_centre": round((results["both_centre"]["new_cells"] - stored) / stored, 4),
                    "change_if_both_touch": round((results["both_touch"]["new_cells"] - stored) / stored, 4)})
    return {"status": "run", "fires": out}


total = sum(r["new_cells"] for r in rows)
excluded = sum(r["new_on_non_burnable"] for r in rows)
by_group = collections.defaultdict(list)
for r in rows:
    by_group[r["group"]].append(r)
summary = {
    "fires": len(rows),
    "a_minutes_match_sources": sum(r["minutes_match_sources"] for r in rows),
    "b_start_inside_burned": sum(r["start_inside_burned"] for r in rows), "b_on_edge": sum(r["on_edge"] for r in rows),
    "c_new_cells": total, "c_on_non_burnable": excluded, "c_share": round(excluded / total, 5),
    "c_fires_affected": sum(r["new_on_non_burnable"] > 0 for r in rows),
    "c_new_disconnected": {r["name"]: r["new_disconnected"] for r in rows if r["new_disconnected"]},
    "d_rasterisation": raster_check(),
    "e_groups": len(by_group), "e_groups_with_several_fires": sum(len(v) > 1 for v in by_group.values()),
    "e_groups_mixing_old_tune_and_test": sum(len({r["part"] for r in v}) > 1 for v in by_group.values()),
    "f_inputs": {"elevation": "known before the fire (static)", "land_cover": "known before the fire (2012 or 2018)",
                 "density": "assumed from land cover, not measured", "start_outline": "mapped, time of mapping availability unknown",
                 "wind": "retrospective: ERA5 reanalysis of hours during the fire",
                 "moisture": "retrospective: mean over the whole window, from ERA5",
                 "suppression": "unknown: crews fought these fires and the engine models none",
                 "unobserved_cells": "no mask in the source; every cell outside the outline counts as unburned"},
    "f_fires_using_wind_after_issue": sum(r["newest_wind_used_min"] > 0 for r in rows),
}
(HERE / "summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
