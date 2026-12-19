import json
from pathlib import Path

import numpy as np
import pytest
import yaml

from fireline.geo import read_geotiff, to_utm
from fireline.importer import ImportProblem, load_outside, main
from fireline.snapshot import load
from fireline.synthetic import make_map

DATA = Path(__file__).parent / "data"
M = make_map(3)
PYPROJ = [(76.7, 11.41, 685478.407, 1261858.411), (76.35, 11.1, 647441.97, 1227370.975),
          (77.15, 11.85, 734226.329, 1310869.768)]  # lon, lat, x, y from pyproj, EPSG:32643
UTM = {"xmin": 682300, "ymax": 1265100, "utm_zone": 43}


def settings(folder, **s):
    path = folder / "settings.yaml"
    path.write_text(yaml.safe_dump(s))
    return path


def cells(folder, name="cells.csv", rows=None, head="row,col,elev,fuel,dens,moist"):
    if rows is None:
        rows = [f"{r},{c},{M.elevation[r, c]:.3f},{0 if M.blocked[r, c] else M.fuel[r, c]},{M.density[r, c]:.4f},"
                f"{M.moisture[r, c]:.4f}" for r in range(64) for c in range(64)]
    (folder / name).write_text("\n".join([head, *rows]) + "\n")
    return rows


COLUMNS = {"elevation": {"column": "elev", "unit": "m"}, "fuel": "fuel",
           "density": {"column": "dens", "unit": "fraction"}, "moisture": {"column": "moist", "unit": "fraction"}}


def one(path, **more):
    return {"path": path, **more}


def said(report, *words):
    return any(all(w in f"{r['kind']} {r['layer']} {r['text']}" for w in words) for r in report.rows)


# ---------- map projection and GeoTIFF, checked against pyproj and tifffile

def test_utm_matches_pyproj():
    for lon, lat, x, y in PYPROJ:
        assert to_utm(lon, lat, 43) == pytest.approx((x, y), abs=0.01)


@pytest.mark.parametrize("name", ["dem_raw", "dem_deflate", "dem_lzw", "dem_predictor3"])
def test_geotiff_reader_matches_tifffile(name):
    a, x, y, sx, sy, epsg = read_geotiff(DATA / f"{name}.tif")
    want = np.load(DATA / "dem_expected.npy").astype(float)
    want[want == -9999] = np.nan
    np.testing.assert_array_equal(a, want)
    assert (x, y, sx, sy, epsg) == (682300, 1265100, 100, 100, 32643)


def test_geotiff_with_tiles_lzw_and_predictor():
    np.testing.assert_array_equal(read_geotiff(DATA / "cover_lonlat.tif")[0], np.load(DATA / "cover_expected.npy"))


def test_labels_weather_and_credits_come_from_the_settings(tmp_path):
    cells(tmp_path)
    day = {"temp_c": 24.5, "humidity": 31.0, "dry_days": 40, "height_m": 2100}
    give = {"label": "synthetic", "units": [[1, 2]], "ignition": [[30, 30]], "about": "Heights (c) Somebody",
            "files": [one("cells.csv", columns=COLUMNS, label="observed")]}
    snap, report = load_outside(settings(tmp_path, weather=day, **give))
    assert snap.weather == day and snap.about == "Heights (c) Somebody" and not said(report, "default", "weather")
    assert {snap.labels[k] for k in ("elevation", "fuel", "density", "moisture", "blocked")} == {"observed"}
    assert {snap.labels[k] for k in ("units", "ignition", "value", "wind_uv")} == {"synthetic"}
    assert said(load_outside(settings(tmp_path, **give))[1], "default", "weather", "no weather")
    for wrong, words in (({"weather": 5}, "weather"), ({"weather": {"temp": 5}}, "unknown setting 'temp'"),
                         ({"weather": {"temp_c": 24}}, "weather: needs exactly"), ({"weather": {**day, "temp_c": "hot"}}, "temp_c must be"),
                         ({"weather": {**day, "humidity": 310}}, "humidity must be"),
                         ({"files": [one("cells.csv", columns=COLUMNS, label="guess")]}, "label must be")):
        with pytest.raises(ValueError, match=words):
            load_outside(settings(tmp_path, **{**give, **wrong}))


# ---------- shapes of file that organisers could plausibly hand out

ELEV = {"elevation": {"column": "elev", "unit": "m"}}
BARE = {"elevation": {"column": "value", "unit": "m"}}
LONG = [f"{r},{c},{M.elevation[r, c]:.1f}" for r in range(64) for c in range(64)]


def height_files(folder):
    """name of the shape -> (file settings, grid settings). Each one holds the heights of map M."""
    z, put = np.round(M.elevation, 1), lambda name, text, **how: (folder / name).write_text(text, **how)
    np.savetxt(folder / "bare.txt", z)
    np.savetxt(folder / "bare.csv", z, delimiter=";", fmt="%.1f")
    put("named.csv", "," + ",".join(map(str, range(64))) + "\n" + "\n".join(f"{r}," + ",".join(map(str, z[r])) for r in range(64)))
    put("letters.csv", ",".join(f"c{c}" for c in range(64)) + "\n" + "\n".join(",".join(map(str, z[r])) for r in range(64)))
    put("title.csv", "Terrain export\nversion 2, made in March\n\nrow,col,elev\n" + "\n".join(LONG))
    put("excel.csv", "row,col,elev\n" + "\n".join(LONG), encoding="utf-16")
    put("number.csv", "cell,elev\n" + "\n".join(f"{64 * r + c},{z[r, c]}" for r in range(64) for c in range(64)))
    put("code.csv", "cell,elev\n" + "\n".join(f"R{r + 1:02}C{c + 1:02},{z[r, c]}" for r in range(64) for c in range(64)))
    put("nested.json", json.dumps({"cells": [{"at": {"x": c, "y": r}, "terrain": {"z": z[r, c]}} for r in range(64) for c in range(64)]}))
    put("keyed.json", json.dumps({f"{r},{c}": {"elev": z[r, c]} for r in range(64) for c in range(64)}))
    put("grids.json", json.dumps({"elev": z.tolist(), "other": z.tolist()}))
    np.save(folder / "one.npy", z)
    np.savez(folder / "fine.npz", elev=np.kron(z, np.ones((2, 2))))
    grid = {"layout": "grid", "columns": BARE}
    return {"plain numbers, spaces": (one("bare.txt", **grid), {}), "plain numbers, semicolons": (one("bare.csv", **grid), {}),
            "grid with counted edges": (one("named.csv", **grid), {}), "grid with column names": (one("letters.csv", **grid), {}),
            "titles above the header": (one("title.csv", columns=ELEV, skip_lines=3), {}), "utf-16": (one("excel.csv", columns=ELEV), {}),
            "running cell number": (one("number.csv", columns={**ELEV, "cell": "cell"}), {}),
            "cell code from 1": (one("code.csv", columns={**ELEV, "cell": "cell"}), {"first_index": 1}),
            "nested json": (one("nested.json", records="cells", columns={"row": "at.y", "col": "at.x", "elevation": {"column": "terrain.z", "unit": "m"}}), {}),
            "json named by cell": (one("keyed.json", columns={**ELEV, "cell": "key"}), {}),
            "json of grids": (one("grids.json", columns=ELEV), {}), "npy": (one("one.npy", columns=BARE), {}),
            "50 m cells": (one("fine.npz", columns=ELEV, grid={"cell_m": 50}), {})}


def test_every_plausible_shape_gives_the_same_heights(tmp_path):
    for shape, (f, grid) in height_files(tmp_path).items():
        snap, report = load_outside(settings(tmp_path, files=[f], grid=grid))
        assert np.abs(snap.elevation - M.elevation).max() < 0.06, shape
        assert not said(report, "wrong") and not said(report, "empty cells") and not said(report, "nothing burns around"), shape


def test_bigger_cells_and_a_smaller_area(tmp_path):
    np.savez(tmp_path / "a.npz", z=M.elevation[::4, ::4])
    f = one("a.npz", columns={"elevation": {"column": "z", "unit": "m"}})
    for south in (False, True):
        snap, report = load_outside(settings(tmp_path, files=[f], grid={"cell_m": 400, "first_row": "south" if south else "north"}))
        want = np.kron(M.elevation[::4, ::4], np.ones((4, 4)))
        np.testing.assert_allclose(snap.elevation, want[::-1] if south else want)
    snap, report = load_outside(settings(tmp_path, files=[f]))  # the same file as 16 x 16 of our cells
    assert snap.burnable[:16, :16].all() and snap.burnable.sum() == 256
    assert said(report, "default", "map", "16 x 16 of the 64 x 64")
    np.savez(tmp_path / "a.npz", z=np.pad(M.elevation, ((10, 26), (20, 16))))  # bigger than our map: pick the part
    snap, _ = load_outside(settings(tmp_path, files=[f], grid={"first_index": [10, 20]}))
    np.testing.assert_allclose(snap.elevation, M.elevation)


def test_single_values_and_points_in_json(tmp_path):
    everything = {"wind": {"speed": 6, "direction": "East"}, "ignition": {"row": 30, "col": 31},
                  "crews": [{"id": "a", "pos": [3, 4]}, {"id": "b", "pos": [5, 6]}],
                  "features": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [76.7, 11.41]}}]}
    (tmp_path / "all.json").write_text(json.dumps(everything))
    cells(tmp_path)
    parts = [one("cells.csv", columns=COLUMNS), one("all.json", records="crews", holds="units", columns={"id": "id", "row": "pos.0", "col": "pos.1"}),
             one("all.json", records="wind", holds="wind", columns={"speed": {"column": "speed", "unit": "m/s"}, "direction": "direction"})]
    point = one("all.json", records="features", holds="ignition", coordinates="lonlat",
                columns={"lon": "geometry.coordinates.0", "lat": "geometry.coordinates.1"})
    for fire, want in ((one("all.json", records="ignition", holds="ignition"), [30, 31]), (point, [32, 31])):
        snap, report = load_outside(settings(tmp_path, files=[*parts, fire], grid=UTM))
        assert snap.ignition.tolist() == [want] and [(u["id"], u["row"], u["col"]) for u in snap.units] == [("a", 3, 4), ("b", 5, 6)]
        np.testing.assert_allclose(snap.wind_uv, [[-6, 0]], atol=1e-9)
        assert said(report, "assumed", "wind", "held for the whole run")


def test_esri_text_grid_by_position_and_by_coordinates(tmp_path):
    big = np.pad(np.round(M.elevation, 1), ((10, 26), (20, 16)), constant_values=-9999)
    text = "\n".join(" ".join(map(str, r)) for r in big)
    head = "ncols 100\nNROWS 100\nxllcorner 680300\nyllcorner 1256100\ncellsize 100\nNODATA_value -9999\n"
    (tmp_path / "a.asc").write_text(head + text)
    f = one("a.asc", columns=BARE)
    for grid in ({"first_index": [10, 20]}, UTM):
        snap, report = load_outside(settings(tmp_path, files=[f], grid=grid))
        assert np.abs(snap.elevation - M.elevation).max() < 0.06 and not said(report, "empty cells")
    (tmp_path / "a.asc").write_text("ncols 16\nnrows 16\ncellsize 400\n" + "\n".join(" ".join(map(str, r)) for r in M.elevation[::4, ::4]))
    snap, _ = load_outside(settings(tmp_path, files=[f]))
    np.testing.assert_allclose(snap.elevation, np.kron(M.elevation[::4, ::4], np.ones((4, 4))))
    for bad, words in (("ncols 3\nnrows 3\n1 2 3 4", "header says 3 x 3"), ("1 2 3", "begin with ncols"), ("ncols 2\nncols 2\nnrows 1\n5 6", "given twice"), ("ncols 2", "begin with ncols"),
                       ("ncols 2\nnrows 1", "header says"), ("ncols 2\nnrows 1\n5 x", "cannot read")):
        (tmp_path / "a.asc").write_text(bad)
        with pytest.raises(ImportProblem, match=words):
            load_outside(settings(tmp_path, files=[f]))


def test_fire_start_numbered_on_a_bigger_map(tmp_path):
    """Found with files from another project: cells numbered from 1 on a 75-wide map, of which ours is a part."""
    cells(tmp_path)
    (tmp_path / "start.csv").write_text("Year,Ncell\n1,4138\n")
    fire = one("start.csv", holds="ignition", columns={"cell": "Ncell"}, grid={"cols": 75, "first_cell": 1, "first_index": [13, 0]})
    snap, _ = load_outside(settings(tmp_path, files=[one("cells.csv", columns=COLUMNS), fire]))
    assert snap.ignition.tolist() == [[42, 12]]


def test_one_map_out_of_a_stack(tmp_path):
    np.savez(tmp_path / "cube.npz", static=np.stack([M.moisture, M.elevation], axis=-1), hourly=np.stack([[M.elevation, M.moisture]] * 3))
    z = lambda name: {"elevation": {"column": name, "unit": "m"}}
    for name, pick in (("static", ["all", "all", 1]), ("hourly", [2, 0, "all", "all"])):
        snap, _ = load_outside(settings(tmp_path, files=[one("cube.npz", columns=z(name), pick=pick)]))
        np.testing.assert_allclose(snap.elevation, M.elevation)
    for extra, words in (({}, "pick"), ({"pick": ["all", "all", 9]}, "outside the array"), ({"pick": "all"}, "two directions")):
        with pytest.raises(ImportProblem, match=words):
            load_outside(settings(tmp_path, files=[one("cube.npz", columns=z("static"), **extra)]))


def test_wind_written_in_every_cell_is_averaged_only_when_asked(tmp_path):
    rows = [f"{r},{c},{4 + 2 * (c % 2)},90" for r in range(64) for c in range(64)]
    cells(tmp_path, rows=rows, head="row,col,speed,dir")
    f = one("cells.csv", holds="wind", columns={"speed": {"column": "speed", "unit": "m/s"}, "direction": "dir"})
    with pytest.raises(ImportProblem, match="average: true"):
        load_outside(settings(tmp_path, files=[f]))
    snap, report = load_outside(settings(tmp_path, files=[{**f, "average": True}]))
    np.testing.assert_allclose(snap.wind_uv, [[-5, 0]], atol=1e-9)
    assert said(report, "assumed", "wind", "average of 4096 rows")


def test_decimal_commas_with_three_digits_are_not_thousands(tmp_path):
    rows = [f"{r};{c};{M.elevation[r, c]:.3f};{M.moisture[r, c]:.3f}".replace(".", ",") for r in range(64) for c in range(64)]
    cells(tmp_path, rows=rows, head="row;col;elev;moist")
    snap, _ = load_outside(settings(tmp_path, files=[one("cells.csv", columns={k: COLUMNS[k] for k in ("elevation", "moisture")})]))
    assert np.abs(snap.elevation - M.elevation).max() < 0.001 and np.abs(snap.moisture - M.moisture).max() < 0.001
    cells(tmp_path, rows=['0,0,"1,850"', '0,1,"2,010"'], head="row,col,elev")
    assert load_outside(settings(tmp_path, files=[one("cells.csv", columns=ELEV)]))[0].elevation[0, :2].tolist() == [1850, 2010]


def test_a_crew_on_water_is_moved_to_land(tmp_path):
    rows = [f"{r},{c},{0 if c < 10 else 1}" for r in range(64) for c in range(64)]
    cells(tmp_path, rows=rows, head="row,col,fuel")
    snap, report = load_outside(settings(tmp_path, files=[one("cells.csv", columns={"fuel": "fuel"})], units=[[20, 5], [20, 30]]))
    assert [(u["row"], u["col"]) for u in snap.units] == [(20, 10), (20, 30)] and said(report, "fixed", "units", "moved to (20, 10)")


# ---------- five messy inputs (my own; the plan also wants five made blind)

def test_messy_1_mixed_units_duplicates_and_gaps(tmp_path):
    rows = cells(tmp_path)
    r, c, z, f, d, m = rows[100].split(",")
    rows[100] = f"{r},{c},{float(z) / 0.3048:.3f} ft,{f},{float(d) * 100:.2f}%,{m}"
    rows[200] = ",".join([*rows[200].split(",")[:2], "-9999", "?", "", "n/a"])
    rows[300] = rows[300].replace(rows[300].split(",")[2], "99999")
    rows += [rows[5], rows[6], "70,3,1500,1,0.5,0.1", "x,3,1500,1,0.5,0.1"]
    cells(tmp_path, rows=rows)
    snap, report = load_outside(settings(tmp_path, files=[one("cells.csv", columns=COLUMNS)]))
    good = np.ones(4096, bool)
    good[[200, 300]] = False
    assert np.abs(snap.elevation - M.elevation).ravel()[good].max() < 0.01
    assert np.abs(snap.density - M.density).ravel()[good].max() < 0.001
    assert (snap.burnable == M.burnable).ravel()[good].all()
    assert abs(snap.elevation.ravel()[200] - M.elevation.ravel()[200]) < 200
    for words in (("fixed", "elevation", "other units"), ("fixed", "repeated"), ("wrong", "impossible", "99999"),
                  ("wrong", "outside the map"), ("wrong", "no usable position"), ("fixed", "empty cells"),
                  ("default", "no wind data"), ("default", "no crew positions")):
        assert said(report, *words), words
    assert snap.labels["elevation"] == "organiser" and snap.labels["value"] == "synthetic"


def test_messy_2_semicolons_decimal_commas_names_and_one_based_south_first(tmp_path):
    names = {1: "Grass", 2: "SHRUB", 3: "Dry Forest", 4: "Tea", 5: "Shola", 0: "Lake"}
    rows = [f"{64 - r};{c + 1};{M.elevation[r, c]:.1f}".replace(".", ",")
            + f";{names[0 if M.blocked[r, c] else M.fuel[r, c]]}" for r in range(64) for c in range(64)]
    cells(tmp_path, rows=rows, head="Zeile; Spalte; Höhe; Typ")
    (tmp_path / "cells.csv").write_bytes((tmp_path / "cells.csv").read_text().encode("latin-1"))
    snap, report = load_outside(settings(
        tmp_path, grid={"first_index": 1, "first_row": "south"}, ignition=[[30, 30]], units=[[1, 2], [3, 4]],
        files=[one("cells.csv", columns={"row": "Zeile", "col": "Spalte", "elevation": {"column": "Höhe", "unit": "m"},
                                         "fuel": {"column": "Typ", "map": {"grass": 1, "shrub": 2, "dry forest": 3,
                                                                           "tea": 4, "shola": 5, "lake": 0}}})]))
    assert np.abs(snap.elevation - M.elevation).max() < 0.06
    assert (snap.burnable == M.burnable).all() and (snap.fuel == M.fuel)[M.burnable].all()
    assert said(report, "decimal comma") and said(report, "Latin-1") and len(snap.units) == 2


def test_messy_3_wind_with_mixed_dates_units_order_and_repeats(tmp_path):
    cells(tmp_path)
    rows = [{"when": "2024-03-11T06:00:00Z", "from": "270", "speed": "18 km/h"},
            {"when": "11/03/2024 07:00", "from": "W", "speed": "5"},
            {"when": "1710144000", "from": 180, "speed": "5 m/s"},   # 08:00 UTC
            {"when": "11 March 2024 13:00", "from": 180, "speed": 10},
            {"when": "11/03/2024 07:00", "from": "W", "speed": "7"},
            {"when": "2024-03-11T09:30:00+05:30", "from": 90, "speed": 3},  # 04:00 UTC, before the start
            {"when": "soon", "from": 90, "speed": 3}, {"when": "2024-03-11T12:00:00Z", "from": 400, "speed": 3},
            {"when": "2024-03-11T12:30:00Z", "from": None, "speed": 3}]
    (tmp_path / "wind.json").write_text(json.dumps({"data": {"hourly": rows}}))
    snap, report = load_outside(settings(tmp_path, files=[
        one("cells.csv", columns=COLUMNS),
        one("wind.json", holds="wind", records="data.hourly", start="2024-03-11T05:00Z",
            columns={"time": "when", "direction": "from", "speed": {"column": "speed", "unit": "m/s"}})]))
    assert snap.wind_time.tolist() == [0, 60, 120, 180, 480]
    np.testing.assert_allclose(snap.wind_uv, [[-3, 0], [5, 0], [6, 0], [0, 5], [0, 10]], atol=1e-9)
    for words in (("two ways",), ("date formats",), ("soon",), ("other units",), ("repeated wind times",),
                  ("out of order",), ("impossible wind",), ("incomplete wind",), ("longest gap",)):
        assert said(report, *words), words


def test_messy_4_rasters_in_two_projections(tmp_path):
    for name in ("dem_lzw.tif", "cover_lonlat.tif"):
        (tmp_path / name).write_bytes((DATA / name).read_bytes())
    (tmp_path / "fires.csv").write_text("lat,lon\n11.41,76.70\n11.41,76.70\n12.9,76.7\n")
    snap, report = load_outside(settings(tmp_path, grid=UTM, files=[
        one("dem_lzw.tif", columns={"elevation": {"column": "value", "unit": "m"}}),
        one("cover_lonlat.tif", columns={"fuel": {"column": "value", "map": {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 1, 7: 2}}}),
        one("fires.csv", holds="ignition", coordinates="lonlat", columns={"lon": "lon", "lat": "lat"})]))
    want = np.load(DATA / "dem_expected.npy")
    ok = want != -9999
    np.testing.assert_allclose(snap.elevation[ok], want[ok])
    x, y = to_utm(76.70, 11.41, 43)
    assert snap.ignition.tolist() == [[int((1265100 - y) // 100), int((x - 682300) // 100)]]
    assert said(report, "outside the map") and not said(report, "fuel", "filled")
    cover = np.load(DATA / "cover_expected.npy")
    r, c = np.indices(cover.shape)
    px, py = to_utm(76.655 + (c + 0.5) * 0.0005, 11.455 - (r + 0.5) * 0.0005, 43)
    for row, col in ((0, 0), (63, 63), (20, 41), (50, 7)):
        inside = ((1265100 - py) // 100 == row) & ((px - 682300) // 100 == col)
        assert snap.fuel[row, col] in {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 1, 7: 2}.values()
        assert snap.fuel[row, col] in [{6: 1, 7: 2}.get(int(k), int(k)) for k in cover[inside]]


def test_messy_5_npz_with_percent_and_flags(tmp_path):
    np.savez(tmp_path / "pack.npz", DEM=M.elevation, veg=np.where(M.blocked, 0, M.fuel), wet=M.moisture * 100,
             lake=M.blocked)
    np.savez(tmp_path / "met.npz", hour=np.arange(5.0), east=np.full(5, 2.0), north=np.zeros(5))
    snap, report = load_outside(settings(tmp_path, label="modelled", files=[
        one("pack.npz", columns={"elevation": {"column": "DEM", "unit": "m"}, "fuel": "veg",
                                 "moisture": {"column": "wet", "unit": "percent"}, "blocked": "lake"}),
        one("met.npz", holds="wind", columns={"time": {"column": "hour", "unit": "h"}, "u": "east", "v": "north"})]))
    np.testing.assert_allclose(snap.moisture, M.moisture)
    assert (snap.blocked == M.blocked).all() and snap.wind_time.tolist() == [0, 60, 120, 180, 240]
    assert snap.labels["elevation"] == "modelled" and said(report, "no vegetation density data")


# ---------- broken files give a message

def break_it(kind, d):
    cells(d)
    good = one("cells.csv", columns=COLUMNS)
    s = {"files": [good]}
    if kind == "no such file":
        good["path"] = "nope.csv"
    elif kind == "wrong column":
        good["columns"] = {"elevation": "height"}
    elif kind == "typo in settings":
        good["colums"] = {}
    elif kind == "unknown unit":
        good["columns"] = {"elevation": {"column": "elev", "unit": "furlong"}}
    elif kind == "empty file":
        (d / "cells.csv").write_text("")
    elif kind == "header only":
        (d / "cells.csv").write_text("row,col,elev\n")
    elif kind == "binary as csv":
        (d / "cells.csv").write_bytes(bytes(range(256)) * 40)
    elif kind == "all off the map":
        cells(d, rows=["900,900,1,1,1,1"])
    elif kind == "broken json":
        (d / "w.json").write_text('{"a": [1, 2')
        s["files"].append(one("w.json", holds="wind"))
    elif kind == "json without the part":
        (d / "w.json").write_text('{"a": []}')
        s["files"].append(one("w.json", holds="wind", records="hourly"))
    elif kind == "wind without time":
        s["files"].append(one("cells.csv", holds="wind", columns={"speed": "elev", "direction": "fuel"}))
    elif kind == "cut off tif":
        (d / "a.tif").write_bytes((DATA / "dem_deflate.tif").read_bytes()[:900])
        s["files"].append(one("a.tif", columns={"elevation": "value"}))
    elif kind == "damaged tif":
        raw = bytearray((DATA / "dem_deflate.tif").read_bytes())
        raw[-3000:] = b"\x07" * 3000
        (d / "a.tif").write_bytes(raw)
        s["files"].append(one("a.tif", columns={"elevation": "value"}))
    elif kind == "wrong projection":
        (d / "a.tif").write_bytes((DATA / "dem_raw.tif").read_bytes())
        s["files"].append(one("a.tif", columns={"elevation": "value"}))
        s["grid"] = {**UTM, "utm_zone": 44}
    elif kind == "broken npz":
        (d / "a.npz").write_bytes(b"PK\x03\x04junk")
        s["files"].append(one("a.npz", columns={"elevation": "z"}))
    elif kind == "unknown type":
        (d / "a.xyz").write_text("1")
        s["files"].append(one("a.xyz"))
    elif kind == "nothing burns":
        s["files"][0]["columns"] = {"fuel": {"column": "fuel", "map": {k: 0 for k in range(6)}}}
    elif kind == "bad point":
        s["ignition"] = [[99, 1]]
    elif kind == "no files":
        s = {}
    elif kind == "not settings":
        s = {"files": "cells.csv"}
    return s


@pytest.mark.parametrize("kind, words", [
    ("no such file", "not found"), ("wrong column", "It has: row, col, elev"), ("typo in settings", "colums"),
    ("unknown unit", "furlong"), ("empty file", "cells.csv"), ("header only", "no rows"), ("binary as csv", "cells.csv"),
    ("all off the map", "no row falls"), ("broken json", "w.json"), ("json without the part", "hourly"),
    ("wind without time", "time"), ("cut off tif", "a.tif"), ("damaged tif", "a.tif"), ("wrong projection", "EPSG"),
    ("broken npz", "a.npz"), ("unknown type", "type"), ("nothing burns", "can burn"), ("bad point", "ignition"),
    ("no files", "at least one file"), ("not settings", "at least one file")])
def test_broken_input_gives_a_message(kind, words, tmp_path, capsys):
    path = settings(tmp_path, **break_it(kind, tmp_path))
    with pytest.raises(ImportProblem, match=words):
        load_outside(path)
    with pytest.raises(SystemExit) as stop:
        main([str(path)])
    assert str(stop.value).startswith("Import stopped.")


def test_random_damage_never_crashes(tmp_path):
    """Flip bytes all over every file type: the result is a map or a message, nothing else."""
    cells(tmp_path, rows=[",".join(map(str, (r, c, 1500, 1, 0.5, 0.1))) for r in range(0, 64, 4) for c in range(0, 64, 4)])
    np.savez(tmp_path / "a.npz", z=np.zeros((64, 64)))
    (tmp_path / "w.json").write_text(json.dumps([{"t": k * 60, "s": 3, "d": 90} for k in range(9)]))
    files = {"cells.csv": one("cells.csv", columns=COLUMNS), "a.npz": one("a.npz", columns={"elevation": "z"}),
             "w.json": one("w.json", holds="wind", columns={"time": {"column": "t", "unit": "min"}, "speed": "s", "direction": "d"})}
    for tif in ("dem_deflate.tif", "dem_lzw.tif"):
        (tmp_path / tif).write_bytes((DATA / tif).read_bytes())
        files[tif] = one(tif, columns={"elevation": "value"})
    rng, stopped = np.random.default_rng(0), 0
    for name, f in files.items():
        good = (tmp_path / name).read_bytes()
        for _ in range(25):
            raw = bytearray(good)
            for at in rng.integers(0, min(len(raw), 3000), rng.integers(1, 12)):
                raw[at] = rng.integers(0, 256)
            (tmp_path / name).write_bytes(raw[:rng.integers(1, len(raw) + 1)] if rng.random() < 0.3 else raw)
            try:
                load_outside(settings(tmp_path, files=[f]))
            except ImportProblem:
                stopped += 1
        (tmp_path / name).write_bytes(good)
    assert stopped > 20


def test_command_saves_map_and_report(tmp_path, capsys):
    cells(tmp_path)
    main([str(settings(tmp_path, files=[one("cells.csv", columns=COLUMNS)])), "--out", str(tmp_path / "out.npz")])
    assert load(tmp_path / "out.npz").elevation.shape == (64, 64)
    assert json.loads((tmp_path / "out.report.json").read_text())
    assert "WARNING" in capsys.readouterr().out
    main(["--peek", str(tmp_path / "cells.csv")])
    assert "Columns: row, col, elev" in capsys.readouterr().out
    (tmp_path / "all.json").write_text(json.dumps({"cells": [{"veg": "grass"}] * 30, "wind": {"speed": 3}, "version": 2}))
    main(["--peek", str(tmp_path / "all.json")])
    out = capsys.readouterr().out
    assert "cells: list of 30" in out and "wind: has speed" in out and "version: 2" in out
    main(["--peek", str(tmp_path / "all.json"), "--records", "cells"])
    assert "veg holds only: grass (30)" in capsys.readouterr().out
