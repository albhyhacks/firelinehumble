"""Turn outside files into a Snapshot, following a YAML settings file. See data/example/import.yaml.

python -m fireline.importer settings.yaml --out data/my_map.npz
python -m fireline.importer --peek some_file.csv      shows the columns and first rows
"""
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.ndimage import distance_transform_edt

from . import CONFIG
from .geo import read_geotiff, to_utm
from .snapshot import LAYERS, N, Snapshot, SnapshotError, save

D = CONFIG["importer"]
LIMITS = CONFIG["limits"]
LENGTH = {"m": 1, "metre": 1, "metres": 1, "meter": 1, "meters": 1, "km": 1000, "ft": 0.3048, "feet": 0.3048}
SHARE = {"fraction": 1, "percent": 0.01, "%": 0.01}
SPEED = {"m/s": 1, "mps": 1, "km/h": 1 / 3.6, "kmh": 1 / 3.6, "kph": 1 / 3.6, "mph": 0.44704,
         "knots": 0.514444, "kt": 0.514444, "kn": 0.514444}
UNITS = {"elevation": LENGTH, "density": SHARE, "moisture": SHARE, "value": {"score": 1}, "road_m": LENGTH, "speed": SPEED,
         "u": SPEED, "v": SPEED, "direction": {"deg": 1, "degrees": 1, "°": 1, "rad": 180 / np.pi}}
WORDS = {"road_m": "road distance", "value": "land value", "density": "vegetation density"}
UNIT_WORDS = {"road_m": " m", "elevation": " m"}
EMPTY = {"", "na", "n/a", "nan", "null", "none", "missing", "?", "-", "--"}
COMPASS = {p: k * 22.5 for k, p in enumerate(
    "n nne ne ene e ese se sse s ssw sw wsw w wnw nw nnw".split())}
YES, NO = {"1", "1.0", "true", "yes", "y", "t"}, {"0", "0.0", "false", "no", "n", "f"}
KEYS = {"": {"grid", "missing_values", "label", "files", "ignition", "units", "defaults"},
        "grid": {"xmin", "ymax", "utm_zone", "first_row", "first_index"},
        "file": {"path", "type", "holds", "separator", "records", "band", "coordinates", "columns", "start",
                 "day_first", "wind_direction_means"},
        "column": {"column", "unit", "unit_column", "map"}}


class ImportProblem(SnapshotError):
    """Something the person running the import can fix. The message says what and where."""


def _check(given, allowed, where):
    if not isinstance(given, dict):
        raise ImportProblem(f"{where}: expected settings as 'name: value' lines")
    for key in given:
        if key not in allowed:
            raise ImportProblem(f"{where}: unknown setting '{key}'. Allowed: {', '.join(sorted(allowed))}")


class Report:
    def __init__(self):
        self.rows = []

    def add(self, kind, layer, text, count=None):
        """kind: wrong (cannot be used), fixed, assumed, or default (a whole layer was missing)."""
        self.rows.append({"kind": kind, "layer": layer, "text": text, "count": None if count is None else int(count)})

    @property
    def warnings(self):
        return [r["text"] for r in self.rows if r["kind"] == "default"]

    def __str__(self):
        names = {"wrong": "Wrong", "fixed": "Fixed", "assumed": "Assumed", "default": "WARNING"}
        return "\n".join(f"{names[r['kind']]:8} {r['layer']}: {r['text']}" for r in self.rows) or "No problems found."


# ---------- reading any file into one table

def _records(found, where):
    """Rows or columns hidden in JSON, as a table."""
    if isinstance(found, list) and found and all(isinstance(x, list) for x in found):
        a = np.array(found, dtype=object)
        if a.ndim == 2:
            return _grid_rows({"value": a})
    if isinstance(found, (list, dict)):
        return pd.json_normalize(found) if isinstance(found, list) else pd.DataFrame(found)
    raise ImportProblem(f"{where}: no table found here. Use 'records' to name the part that holds the rows")


def _grid_rows(arrays):
    shape = next(iter(arrays.values())).shape
    rows, cols = np.indices(shape)
    return pd.DataFrame({"row": rows.ravel(), "col": cols.ravel(), **{k: a.ravel() for k, a in arrays.items()}})


def read_table(path, f, report):
    kind = f.get("type") or {".csv": "csv", ".txt": "csv", ".tsv": "csv", ".json": "json", ".npz": "npz",
                             ".tif": "geotiff", ".tiff": "geotiff"}.get(path.suffix.lower())
    if kind == "csv":
        options = {"sep": f.get("separator"), "engine": "python", "dtype": str, "keep_default_na": False,
                   "skipinitialspace": True, "on_bad_lines": lambda bad: lost.append(bad)}
        lost = []
        try:
            table = pd.read_csv(path, encoding="utf-8-sig", **options)
        except UnicodeDecodeError:
            lost.clear()
            table = pd.read_csv(path, encoding="latin-1", **options)
            report.add("assumed", path.name, "text is not UTF-8, read as Latin-1")
        if lost:
            report.add("wrong", path.name, f"{len(lost)} rows had too many fields and were left out", len(lost))
        table.columns = [str(c).strip() for c in table.columns]
        return table
    if kind == "json":
        found = json.loads(path.read_text(encoding="utf-8-sig"))
        for part in filter(None, str(f.get("records") or "").split(".")):
            if not isinstance(found, dict) or part not in found:
                has = ", ".join(found) if isinstance(found, dict) else "a list"
                raise ImportProblem(f"{path.name}: no part called '{part}'. It has: {has}")
            found = found[part]
        return _records(found, path.name)
    if kind == "npz":
        with np.load(path, allow_pickle=False) as z:
            arrays = {k: z[k] for k in z.files}
        if not arrays:
            raise ImportProblem(f"{path.name}: the file is empty")
        wanted = {c["column"] for c in _columns(f).values()} & set(arrays) or set(arrays)
        shapes = {arrays[k].shape for k in wanted}
        if len(shapes) > 1:
            raise ImportProblem(f"{path.name}: arrays have different shapes {sorted(shapes)}. List them as separate files")
        arrays = {k: arrays[k] for k in arrays if k in wanted or arrays[k].shape in shapes}
        return _grid_rows(arrays) if len(next(iter(shapes))) == 2 else pd.DataFrame(arrays)
    if kind == "geotiff":
        a, x0, y0, sx, sy, epsg = read_geotiff(path, f.get("band", 1))
        table = _grid_rows({"value": a})
        if x0 is not None:
            table["x"], table["y"] = x0 + (table["col"] + 0.5) * sx, y0 - (table["row"] + 0.5) * sy
            table.attrs["epsg"] = epsg
        return table
    raise ImportProblem(f"{path.name}: cannot tell the file type. Set 'type' to csv, json, npz or geotiff")


# ---------- cleaning columns

def _columns(f):
    out = {}
    for name, c in (f.get("columns") or {}).items():
        c = {"column": c} if not isinstance(c, dict) else c
        _check(c, KEYS["column"], f"{f['path']}, column for {name}")
        if "column" not in c:
            raise ImportProblem(f"{f['path']}, {name}: say which 'column' to read")
        out[name] = {**c, "column": str(c["column"])}
    return out


class Cleaner:
    """Reads named columns of one table, noting everything it had to change."""

    def __init__(self, table, f, missing, report):
        self.table, self.name, self.report = table, f["path"], report
        self.columns, self.missing = _columns(f), missing
        self.day_first = f.get("day_first")

    def has(self, layer):
        return layer in self.columns

    def text(self, layer, column=None):
        column = column or self.columns[layer]["column"]
        if column not in self.table.columns:
            raise ImportProblem(f"{self.name}: no column '{column}' for {layer}. "
                                f"It has: {', '.join(map(str, self.table.columns))}")
        s = self.table[column].map(lambda x: "" if x is None else str(x).strip())
        return s.mask(s.str.lower().isin(EMPTY) | s.isin(self.missing), None)

    def numbers(self, layer, units=None):
        c, s = self.columns[layer], self.text(layer)
        # "12,5" is a decimal comma, "1,250" is a thousands mark.
        comma = s.str.match(r"^[-+]?\d+,(?:\d{1,2}|\d{4,})(?:\D|$)").fillna(False).astype(bool)
        if comma.any():
            s = s.where(~comma, s.str.replace(",", ".", n=1, regex=False))
            self.report.add("fixed", layer, f"{comma.sum()} values in {self.name} use a decimal comma", comma.sum())
        parts = s.str.extract(r"^([-+]?(?:\d[\d,]*\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*(.*)$")
        value = pd.to_numeric(parts[0].str.replace(",", "", regex=False), errors="coerce")
        bad = s.notna() & value.isna()
        if layer == "direction":
            points = s.str.lower().map(COMPASS)
            value, bad = value.fillna(points), bad & points.isna()
            parts[1] = parts[1].where(points.isna(), "")
        if bad.any():
            self.report.add("wrong", layer, f"{bad.sum()} values in {self.name} are not numbers, such as "
                                            f"'{s[bad].iloc[0]}', treated as missing", bad.sum())
        if units is None:
            return value
        usual = str(c.get("unit") or next(iter(units)))
        if usual.lower() not in units:
            raise ImportProblem(f"{self.name}, {layer}: unknown unit '{usual}'. Known: {', '.join(units)}")
        if not c.get("unit") and not c.get("unit_column"):
            self.report.add("assumed", layer, f"no unit given for {self.name}, taken as {usual}")
        own = parts[1].fillna("").str.strip().str.lower()
        if c.get("unit_column"):
            own = own.where(own != "", self.text(layer, c["unit_column"]).fillna("").str.lower())
        factor = own.where(own != "", usual.lower()).map(units)
        strange = value.notna() & factor.isna()
        if strange.any():
            self.report.add("wrong", layer, f"{strange.sum()} values in {self.name} have an unknown unit "
                                            f"'{own[strange].iloc[0]}', treated as missing", strange.sum())
        other = value.notna() & factor.notna() & (factor != units[usual.lower()])
        if other.any():
            self.report.add("fixed", layer, f"{other.sum()} values in {self.name} were in other units than {usual}, "
                                            "converted", other.sum())
        return value * factor

    def minutes(self, start):
        """Times as minutes after `start`, from numbers of minutes or almost any date format."""
        s, c = self.text("time"), self.columns["time"]
        unit = c.get("unit")
        if unit:
            scale = {"min": 1, "minutes": 1, "h": 60, "hours": 60, "s": 1 / 60, "seconds": 1 / 60}
            if unit not in scale and unit != "epoch":
                raise ImportProblem(f"{self.name}, time: unknown unit '{unit}'. Known: {', '.join(scale)}, epoch")
            number = pd.to_numeric(s, errors="coerce")
            if unit != "epoch":
                return number * scale[unit], None
            when = pd.to_datetime(number, unit="s", utc=True)
        else:
            first = re.compile(r"^(\d{1,2})[/.-](\d{1,2})[/.-]\d{2,4}")
            pairs = [tuple(map(int, m.groups())) for m in map(first.match, s.dropna()) if m]
            day_first = self.day_first
            if pairs and day_first is None:
                day_first = not any(b > 12 for _, b in pairs)
                if not any(a > 12 or b > 12 for a, b in pairs):
                    self.report.add("assumed", "time", f"dates like {pairs[0][0]}/{pairs[0][1]} in {self.name} could be "
                                                       "read two ways, taken as day first. Set day_first to change it")
            when = s.map(lambda x: self._date(x, bool(day_first)))
            when = pd.to_datetime(when, utc=True)
            shapes = s.dropna().map(lambda x: re.sub(r"\d+", "0", x)).nunique()
            if shapes > 1:
                self.report.add("fixed", "time", f"{shapes} different date formats in {self.name} brought together")
        bad = s.notna() & when.isna()
        if bad.any():
            self.report.add("wrong", "time", f"{bad.sum()} times in {self.name} could not be read, such as "
                                             f"'{s[bad].iloc[0]}', rows left out", bad.sum())
        if not when.notna().any():
            raise ImportProblem(f"{self.name}, time: no readable times in column '{c['column']}'")
        zero = pd.to_datetime(start, utc=True) if start else when.min()
        if not start:
            self.report.add("assumed", "time", f"no 'start' given for {self.name}, minute 0 is the first reading, {zero}")
        return (when - zero).dt.total_seconds() / 60, zero

    @staticmethod
    def _date(x, day_first):
        if x is None:
            return None
        if re.fullmatch(r"\d{9,10}", x):
            return pd.Timestamp(int(x), unit="s", tz="UTC")
        try:
            iso = re.match(r"^\d{4}", x)
            t = pd.to_datetime(x, dayfirst=day_first and not iso)
            return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
        except (ValueError, TypeError, OverflowError):
            return None

    def cells(self, grid):
        """Row and column on our grid for every line; nan when it has no usable place."""
        where, raster = self.where, "x" in self.table.columns and "epsg" in self.table.attrs
        if not where and raster and grid.get("xmin") is not None:
            epsg = self.table.attrs["epsg"]
            where = "lonlat" if epsg == 4326 else "xy"
            zone = grid.get("utm_zone")
            if where == "xy" and epsg and zone and epsg != 32600 + zone:
                raise ImportProblem(f"{self.name}: its map projection is EPSG:{epsg}, but the grid is EPSG:{32600 + zone}")
            x, y = self.table["x"], self.table["y"]
        elif not where:
            where = "rowcol"
            for k in ("row", "col"):
                self.columns.setdefault(k, {"column": k})
        if where == "rowcol":
            first = grid.get("first_index", 0)
            first = 0 if "epsg" in self.table.attrs or not self._given_cells else first
            r, c = self.numbers("row") - first, self.numbers("col") - first
            if grid.get("first_row", "north") == "south":
                r = N - 1 - r
            return r, c
        if grid.get("xmin") is None or grid.get("ymax") is None:
            raise ImportProblem(f"{self.name}: to place coordinates, set xmin and ymax under 'grid'")
        if where == "lonlat":
            if not grid.get("utm_zone"):
                raise ImportProblem(f"{self.name}: to place longitude and latitude, set utm_zone under 'grid'")
            if not raster:
                x, y = self.numbers("lon"), self.numbers("lat")
            x, y = to_utm(x, y, grid["utm_zone"])
        elif not raster:
            x, y = self.numbers("x"), self.numbers("y")
        size = CONFIG["grid"]["cell_m"]
        return np.floor((grid["ymax"] - y) / size), np.floor((x - grid["xmin"]) / size)

    def place(self, f, grid):
        self.where = f.get("coordinates")
        if self.where not in (None, "rowcol", "xy", "lonlat"):
            raise ImportProblem(f"{self.name}: coordinates must be rowcol, xy or lonlat")
        self._given_cells = self.has("row") or self.has("col")
        r, c = self.cells(grid)
        lost = r.isna() | c.isna() | (r % 1 != 0) | (c % 1 != 0)
        out = ~lost & ~(r.between(0, N - 1) & c.between(0, N - 1))
        if lost.any():
            self.report.add("wrong", self.name, f"{lost.sum()} rows have no usable position, left out", lost.sum())
        if out.any():
            self.report.add("wrong", self.name, f"{out.sum()} rows lie outside the map, left out", out.sum())
        keep = ~(lost | out)
        if not keep.any():
            raise ImportProblem(f"{self.name}: no row falls on the {N} x {N} map. Check coordinates, xmin, ymax, "
                                "first_index and first_row")
        return r, c, keep


# ---------- building layers

def _layer(cleaner, name, r, c, keep, report):
    """One map layer: values in range, one per cell, nan where nothing is known."""
    if name in ("fuel", "blocked"):
        v = _classes(cleaner, name, report)
    else:
        v = cleaner.numbers(name, UNITS[name])
        if name in ("density", "moisture") and (cleaner.columns[name].get("unit") or "fraction") == "fraction":
            big = (v > 1) & (v <= 100)
            if big.any():
                report.add("assumed", name, f"{big.sum()} values above 1 in {cleaner.name} taken as percent", big.sum())
                v = v.where(~big, v / 100)
        lo, hi = LIMITS[name]
        wild = v.notna() & ~v.between(lo, hi)
        if wild.any():
            report.add("wrong", name, f"{wild.sum()} impossible values in {cleaner.name}, such as {v[wild].iloc[0]:g}, "
                                      "treated as missing", wild.sum())
            v = v.where(~wild)
    ok = keep & v.notna()
    if not ok.any():
        return np.full((N, N), np.nan)
    cell = (r[ok] * N + c[ok]).astype(int)
    groups = v[ok].groupby(cell)
    many = groups.size()
    if (many > 1).any() and "epsg" not in cleaner.table.attrs:
        clash = int((groups.nunique() > 1).sum())
        how = "the most common value" if name in ("fuel", "blocked") else "the median"
        report.add("fixed", name, f"{int((many - 1).sum())} repeated rows in {cleaner.name}"
                   + (f", {clash} cells disagreed and got {how}" if clash else ", all agreed"), (many - 1).sum())
    one = groups.agg(lambda x: x.mode().iloc[0]) if name in ("fuel", "blocked") else \
        groups.mean() if "epsg" in cleaner.table.attrs else groups.median()
    grid = np.full(N * N, np.nan)
    grid[one.index] = one.to_numpy(float)
    return grid.reshape(N, N)


def _classes(cleaner, name, report):
    s, names = cleaner.text(name).str.lower(), cleaner.columns[name].get("map")
    if name == "blocked" and not names:
        v = s.map({**dict.fromkeys(YES, 1), **dict.fromkeys(NO, 0)})
    else:
        fuels = CONFIG["fuels"]
        book = {str(k): k for k in fuels} | {f"{k}.0": k for k in fuels} | {f["name"]: k for k, f in fuels.items()}
        if names:
            book = {str(k).strip().lower(): x for k, x in names.items()} | {f"{k}.0": x for k, x in names.items()}
            if not set(book.values()) <= set(fuels):
                raise ImportProblem(f"{cleaner.name}, {name}: 'map' must lead to our classes {sorted(fuels)}")
        v = s.map(book)
    strange = s.notna() & v.isna()
    if strange.any():
        report.add("wrong", name, f"{strange.sum()} unknown classes in {cleaner.name}: "
                   f"{', '.join(sorted(s[strange].unique())[:5])}, treated as missing. Add them under 'map'", strange.sum())
    return v.astype(float)


def _fill(grid, name, report):
    gaps = np.isnan(grid)
    if gaps.any():
        near = distance_transform_edt(gaps, return_distances=False, return_indices=True)
        grid = grid[tuple(near)]
        share = gaps.mean()
        report.add("fixed", name, f"{gaps.sum()} empty cells ({share:.0%}) filled from the nearest known cell", gaps.sum())
        if share > 0.5:
            report.add("default", name, f"{name} is mostly guessed: only {1 - share:.0%} of cells had data")
    return grid


def _wind(cleaner, f, report):
    if not cleaner.has("time"):
        raise ImportProblem(f"{cleaner.name}: wind needs a 'time' column")
    minute, _ = cleaner.minutes(f.get("start"))
    if cleaner.has("u") and cleaner.has("v"):
        u, v = cleaner.numbers("u", SPEED), cleaner.numbers("v", SPEED)
    elif cleaner.has("speed") and cleaner.has("direction"):
        speed, a = cleaner.numbers("speed", SPEED), cleaner.numbers("direction", UNITS["direction"])
        bad = (speed < 0) | ~a.between(0, 360)
        if (bad & speed.notna() & a.notna()).any():
            report.add("wrong", "wind", f"{bad.sum()} impossible wind readings in {cleaner.name} left out", bad.sum())
        means = f.get("wind_direction_means", "from")
        if means not in ("from", "to"):
            raise ImportProblem(f"{cleaner.name}: wind_direction_means must be from or to")
        sign = -1 if means == "from" else 1
        a = np.radians(a.where(~bad))
        u, v = sign * speed * np.sin(a), sign * speed * np.cos(a)
    else:
        raise ImportProblem(f"{cleaner.name}: wind needs columns for speed and direction, or for u and v")
    t = pd.DataFrame({"minute": minute, "u": u, "v": v})
    fast = np.hypot(t["u"], t["v"]) > LIMITS["wind_speed_max"]
    if fast.any():
        report.add("wrong", "wind", f"{fast.sum()} wind readings above {LIMITS['wind_speed_max']:g} m/s left out", fast.sum())
    gone = t.isna().any(axis=1) & ~fast
    if gone.any():
        report.add("fixed", "wind", f"{gone.sum()} incomplete wind readings in {cleaner.name} left out, "
                                    "the reading before them is held", gone.sum())
    t = t[~fast & ~gone]
    if t.empty:
        raise ImportProblem(f"{cleaner.name}: no usable wind readings")
    if t["minute"].duplicated().any():
        n = t["minute"].duplicated().sum()
        report.add("fixed", "wind", f"{n} repeated wind times averaged", n)
    if not t["minute"].is_monotonic_increasing:
        report.add("fixed", "wind", "wind readings were out of order, sorted")
    t = t.groupby("minute").mean().sort_index()
    before = t.index <= 0
    if before.any():
        t = t[before.cumsum() >= before.sum()]  # only the last reading before the start still blows
        t.index = [0.0, *t.index[1:]]
    else:
        report.add("assumed", "wind", f"first reading comes {t.index[0]:g} min after the start, used from minute 0")
        t.index = [0.0, *t.index[1:]]
    wait = np.diff(t.index)
    if len(wait) and wait.max() > D["wind_gap_min"]:
        report.add("assumed", "wind", f"longest gap between readings is {wait.max():g} min, the last wind is held")
    return t.index.to_numpy(float), t[["u", "v"]].to_numpy()


def _points(cleaner, r, c, keep):
    ids = cleaner.text("id") if cleaner.has("id") else pd.Series([None] * len(r), index=r.index)
    return [(ids[k], int(r[k]), int(c[k])) for k in r.index[keep]]


def _build(settings, folder):
    report = Report()
    _check(settings, KEYS[""], "settings")
    grid = settings.get("grid") or {}
    _check(grid, KEYS["grid"], "grid")
    missing = {str(x) for x in settings.get("missing_values") or ()} | {"-9999", "-9999.0", "-999", "-999.0"}
    label = settings.get("label", "organiser")
    layers, wind, fires, crews = {}, None, [], []
    files = settings.get("files") or []
    if not isinstance(files, list) or not files:
        raise ImportProblem("settings: list at least one file under 'files'")
    for k, f in enumerate(files):
        _check(f, KEYS["file"], f"file {k + 1}")
        if "path" not in f:
            raise ImportProblem(f"file {k + 1}: 'path' is missing")
        path = folder / f["path"]
        if not path.is_file():
            raise ImportProblem(f"{f['path']}: file not found in {folder}")
        holds = f.get("holds", "cells")
        if holds not in ("cells", "wind", "ignition", "units"):
            raise ImportProblem(f"{f['path']}: 'holds' must be cells, wind, ignition or units")
        try:
            table = read_table(path, f, report)
            if not len(table):
                raise ImportProblem(f"{f['path']}: the file has no rows")
            cleaner = Cleaner(table, f, missing, report)
            if holds == "wind":
                wind = _wind(cleaner, f, report)
                continue
            places = cleaner.place(f, grid)
            if holds == "cells":
                names = [n for n in cleaner.columns if n not in ("row", "col", "x", "y", "lon", "lat")]
                if not names:
                    raise ImportProblem(f"{f['path']}: say which map layers it has under 'columns'")
                for name in names:
                    if name not in ("elevation", "fuel", "density", "moisture", "blocked", "value", "road_m"):
                        raise ImportProblem(f"{f['path']}: unknown layer '{name}'. Known: elevation, fuel, density, "
                                            "moisture, blocked, value, road_m")
                    layers[name] = _layer(cleaner, name, *places, report)
            else:
                (fires if holds == "ignition" else crews).extend(_points(cleaner, *places))
        except ImportProblem:
            raise
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, ArithmeticError,
                pd.errors.ParserError, zipfile.BadZipFile, EOFError, MemoryError) as e:
            raise ImportProblem(f"{f['path']}: cannot read this file ({e or type(e).__name__})") from e
        except Exception as e:  # zlib, struct and csv raise their own kinds
            raise ImportProblem(f"{f['path']}: the file looks damaged ({e or type(e).__name__})") from e
    return _finish(settings, layers, wind, fires, crews, label, report), report


def _finish(settings, layers, wind, fires, crews, label, report):
    defaults = {**D["defaults"], **(settings.get("defaults") or {})}
    _check(defaults, set(D["defaults"]), "defaults")
    labels, done = {k: label for k in LAYERS}, {}
    for name, value in defaults.items():
        known = layers.get(name)
        if known is None or np.isnan(known).all():
            report.add("default", name, f"no {WORDS.get(name, name)} data, using {value:g}{UNIT_WORDS.get(name, '')} everywhere")
            done[name], labels[name] = np.full((N, N), float(value)), "synthetic"
        else:
            done[name] = _fill(known, name, report)
    if "blocked" in layers and not np.isnan(layers["blocked"]).all():
        empty = np.isnan(layers["blocked"])
        if empty.any():
            report.add("assumed", "blocked", f"{empty.sum()} cells without data taken as passable", empty.sum())
        blocked = np.nan_to_num(layers["blocked"]) > 0
    else:
        blocked = done["fuel"] == 0
        report.add("assumed", "blocked", "no water layer, cells with fuel class 0 are taken as water")
    if wind is None:
        w = D["default_wind"]
        a = np.radians(w["from_deg"])
        wind = np.zeros(1), np.array([[-w["speed"] * np.sin(a), -w["speed"] * np.cos(a)]])
        labels["wind_time"] = labels["wind_uv"] = "synthetic"
        report.add("default", "wind", f"no wind data, using {w['speed']:g} m/s from {w['from_deg']:g} degrees throughout")

    def listed(name):
        given = settings.get(name) or []
        if not all(isinstance(p, list) and len(p) == 2 and all(isinstance(x, int) and 0 <= x < N for x in p) for p in given):
            raise ImportProblem(f"{name}: write positions as [row, col] with whole numbers from 0 to {N - 1}")
        return [(None, *p) for p in given]

    burnable = (done["fuel"] > 0) & ~blocked
    if not burnable.any():
        raise ImportProblem("no cell can burn. Check the fuel 'map' and the water layer")
    near = distance_transform_edt(~burnable, return_distances=False, return_indices=True)
    fires = fires or listed("ignition")
    if not fires:
        fires, labels["ignition"] = [(None, N // 2, N // 2)], "synthetic"
        report.add("default", "ignition", "no ignition point, the fire starts in the middle of the map")
    spots = []
    for _, r, c in fires:
        a, b = int(near[0, r, c]), int(near[1, r, c])
        if (a, b) != (r, c):
            report.add("fixed", "ignition", f"point ({r}, {c}) cannot burn, moved to ({a}, {b})")
        if [a, b] not in spots:
            spots.append([a, b])
    crews = crews or listed("units")
    if not crews:
        crews, labels["units"] = [(None, r, c) for r, c in D["default_units"]], "synthetic"
        report.add("default", "units", f"no crew positions, using {len(crews)} crews near the corners")
    units, seen = [], set()
    for k, (uid, r, c) in enumerate(crews):
        uid = uid or f"unit-{k + 1}"
        if uid in seen:
            report.add("fixed", "units", f"crew {uid} is listed twice, kept the first")
            continue
        seen.add(uid)
        units.append({"id": uid, "row": r, "col": c})
    return Snapshot(**done, blocked=blocked, wind_time=wind[0], wind_uv=wind[1], ignition=np.array(spots),
                    units=units, labels=labels)


def load_outside(settings_path):
    """(Snapshot, Report). Raises ImportProblem with a message a person can act on."""
    path = Path(settings_path)
    try:
        settings = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as e:
        raise ImportProblem(f"cannot read the settings file {path.name}: {e}") from e
    return _build(settings or {}, path.parent)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Import outside data as a Fireline map.")
    ap.add_argument("settings", nargs="?")
    ap.add_argument("--out", help="where to save the map, such as data/my_map.npz")
    ap.add_argument("--peek", help="show the columns of a file and stop")
    ap.add_argument("--records", help="with --peek: the part of a JSON file that holds the rows")
    a = ap.parse_args(argv)
    try:
        if a.peek:
            table = read_table(Path(a.peek), {"path": a.peek, "records": a.records}, Report())
            print(f"{len(table)} rows. Columns: {', '.join(map(str, table.columns))}\n{table.head().to_string()}")
            return
        if not a.settings:
            ap.error("give a settings file, or --peek a data file")
        snap, report = load_outside(a.settings)
        print(report)
        if a.out:
            out = Path(a.out).with_suffix(".npz")
            out.parent.mkdir(parents=True, exist_ok=True)
            save(snap, out)
            out.with_suffix(".report.json").write_text(json.dumps(report.rows, indent=1))
            print(f"Saved {out}")
    except (SnapshotError, OSError, ValueError) as e:
        sys.exit(f"Import stopped. {e}")


if __name__ == "__main__":
    main()
