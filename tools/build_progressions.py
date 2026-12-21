"""Every mapped time of every PT-FireSprd v2.0 fire, with the layers around it. Online, once:

    datasets/raw/.venv/bin/python tools/build_progressions.py

Needs rasterio, pyshp, pyproj and shapely. Writes datasets/processed/ptfs/<fire>.npz and manifest.json. Each map is
sized to its fire (100 m cells), so large fires are not dropped as they were by the 64 x 64 sets.

arrival    minutes after the first mapped time by which the cell had burned; inf never; nan burned at an unknown time
after      minutes after which it burned (start of its progression polygon), same codes
Land cover is CORINE of 2012 for fires up to 2018 and 2018 later, so it never shows the fire's own scar.
Weather is ERA5 at the first mapped cells: reanalysis, not what was known at the time.
"""
import json
import sys
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
import rasterio
import shapefile
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds

sys.path.insert(0, str(Path(__file__).parent))
from get_real_set import ROOT, outline  # noqa: E402

L2 = ROOT / "datasets" / "raw" / "pt_firesprd_v2" / "x" / "L2_FireBehavior" / "PT-FireProg_v2.0_L2.shp"
OUT = ROOT / "datasets" / "processed" / "ptfs"
CRS, CELL, MARGIN, WIDEST = "EPSG:32629", 100, 10_000, 800  # metres of margin (no map edge inside a scored zone), most cells a side
HOURLY = "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,wind_direction_10m,wind_gusts_10m"


def fetch(url, data=None, tries=6):
    for k in range(tries):
        try:
            with urlopen(Request(url, data=data, headers={"User-Agent": "research-client"}), timeout=180) as r:
                return json.load(r)
        except (OSError, ValueError) as e:
            if k == tries - 1:
                raise
            print(f"  retry {k + 1}: {e}", flush=True)
            time.sleep(65 if "429" in str(e) else 5 * 2 ** k)


def when(text):
    try:
        return datetime.fromisoformat(str(text).strip())
    except ValueError:
        return None


def burn_times(rows, grid, shape):
    """arrival, after (minutes from t0) and t0, or None when the fire has no dated polygon."""
    dated, unknown = [], []
    for r, g in rows:
        kind, begin, end = r["type"].lower(), when(r["sdate"]), when(r["edate"])
        if g.is_empty:
            continue
        if kind == "z" and begin:          # flaming zone seen at `begin`: burned by then
            dated.append((begin, None, g))
        elif kind == "p" and end:          # progression: burned between `begin` and `end`
            dated.append((end, begin, g))
        else:
            unknown.append(g)
    if not dated:
        return None
    t0 = min(end for end, _, _ in dated)
    arrival, after = np.full(shape, np.inf, np.float32), np.full(shape, np.inf, np.float32)
    for g in unknown:
        inside = rasterize([g], shape, transform=grid).astype(bool)
        arrival[inside] = after[inside] = np.nan
    for end, begin, g in sorted(dated, key=lambda d: d[0], reverse=True):  # earliest written last
        inside = rasterize([g], shape, transform=grid).astype(bool)
        arrival[inside] = (end - t0).total_seconds() / 60
        after[inside] = (begin - t0).total_seconds() / 60 if begin else np.nan
    return arrival, after, t0


def first_place(arrival, first, x0, y1):
    """Projected position of the middle of the cells of the first map."""
    rows, cols = np.nonzero(arrival == first)
    return float(x0 + CELL * (cols.mean() + 0.5)), float(y1 - CELL * (rows.mean() + 0.5))


def heights(grid, shape, box):
    to_deg = Transformer.from_crs(CRS, 4326, always_xy=True)
    lon, lat = to_deg.transform([box[0], box[2], box[0], box[2]], [box[1], box[1], box[3], box[3]])
    out, used = np.full(shape, np.nan, np.float32), []
    for n in range(int(np.floor(min(lat))), int(np.floor(max(lat))) + 1):
        for w in range(int(np.floor(min(lon))), int(np.floor(max(lon))) + 1):
            tile = f"Copernicus_DSM_COG_10_N{n:02}_00_W{-w:03}_00_DEM"
            url = f"https://copernicus-dem-30m.s3.amazonaws.com/{tile}/{tile}.tif"
            left, right = max(min(lon), w), min(max(lon), w + 1)
            bottom, top = max(min(lat), n), min(max(lat), n + 1)
            for k in range(4):
                try:
                    with rasterio.open(url) as src:
                        window = from_bounds(left - .01, bottom - .01, right + .01, top + .01, src.transform)
                        window = window.intersection(rasterio.windows.Window(0, 0, src.width, src.height))
                        data = src.read(1, window=window)
                        part = np.full(shape, np.nan, np.float32)
                        reproject(data, part, src_transform=src.window_transform(window), src_crs=src.crs,
                                  dst_transform=grid, dst_crs=CRS, dst_nodata=np.nan, resampling=Resampling.average)
                    used.append(url)
                    out = np.where(np.isnan(out), part, out)
                    break
                except rasterio.errors.RasterioError as e:
                    if "404" in str(e):   # a tile that is all sea does not exist
                        break
                    if k == 3:
                        raise
                    time.sleep(10)
    return np.nan_to_num(out, nan=0.0), used


def cover(year, grid, shape, box):
    """CORINE level-3 code per cell, 0 where the service has nothing (sea)."""
    url = f"https://image.discomap.eea.europa.eu/arcgis/rest/services/Corine/CLC{year}_WM/MapServer/0/query"
    features, offset = [], 0
    while True:
        q = dict(where="1=1", geometry=",".join(map(str, box)), geometryType="esriGeometryEnvelope", inSR=32629,
                 outSR=32629, outFields=f"Code_{year % 100}", f="geojson", resultOffset=offset, orderByFields="OBJECTID",
                 geometryPrecision=0)
        page = fetch(url, data=urlencode(q).encode())
        features += page["features"]
        more = page.get("exceededTransferLimit") or page.get("properties", {}).get("exceededTransferLimit")
        if not more:
            break
        offset += len(page["features"])
    codes = rasterize([(f["geometry"], int(f["properties"][f"Code_{year % 100}"])) for f in features if f["geometry"]],
                      shape, transform=grid, dtype="int32")
    return codes.astype(np.int16), url


def weather(lat, lon, first, last):
    url = "https://archive-api.open-meteo.com/v1/archive?" + urlencode(dict(
        latitude=round(lat, 4), longitude=round(lon, 4), start_date=f"{first:%Y-%m-%d}", end_date=f"{last:%Y-%m-%d}",
        models="era5", hourly=HOURLY, wind_speed_unit="ms", timezone="Europe/Lisbon"))
    a = fetch(url)
    return a["hourly"], a["elevation"], url


def one(name, rows):
    if (OUT / f"{name}.npz").exists():
        return "kept"
    shapes = [g for _, g in rows if not g.is_empty]
    bounds = np.array([g.bounds for g in shapes])
    x0 = (bounds[:, 0].min() - MARGIN) // CELL * CELL
    y1 = -((-(bounds[:, 3].max() + MARGIN)) // CELL) * CELL
    width = int((bounds[:, 2].max() + MARGIN - x0) // CELL) + 1
    height = int((y1 - bounds[:, 1].min() + MARGIN) // CELL) + 1
    if max(width, height) > WIDEST:
        return "wider than the limit"
    grid, shape = from_origin(x0, y1, CELL, CELL), (height, width)
    box = (x0, y1 - height * CELL, x0 + width * CELL, y1)
    burned = burn_times(rows, grid, shape)
    if burned is None:
        return "no dated polygon"
    arrival, after, t0 = burned
    times = np.unique(arrival[np.isfinite(arrival)])
    if len(times) < 2:
        return "one mapped time only"
    elevation, dem = heights(grid, shape, box)
    year = 2012 if t0.year <= 2018 else 2018
    codes, clc = cover(year, grid, shape, box)
    # Weather is read where the fire was FIRST mapped: known at every issue time. The map's middle depends on the final extent.
    east, north = first_place(arrival, times[0], x0, y1)
    lon, lat = Transformer.from_crs(CRS, 4326, always_xy=True).transform(east, north)
    end = t0 + timedelta(minutes=float(times[-1]))
    hours, ref_height, meteo = weather(lat, lon, t0 - timedelta(days=60), end + timedelta(days=2))
    stamp = np.array([(datetime.fromisoformat(t) - t0).total_seconds() / 60 for t in hours["time"]], np.float64)
    wx = {k: np.array(hours[k], np.float32) for k in HOURLY.split(",")}
    info = {"name": name, "t0": f"{t0:%Y-%m-%d %H:%M}", "x0": float(x0), "y1": float(y1), "crs": CRS, "cell_m": CELL,
            "lat": lat, "lon": lon, "clc_year": year, "weather_height_m": ref_height, "qc": int(rows[0][0]["qc"]),
            "times": [float(t) for t in times], "sources": [*dem, clc, meteo]}
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / f"{name}.tmp.npz"
    np.savez_compressed(tmp, arrival=arrival, after=after, elevation=elevation, landcover=codes, wx_min=stamp,
                        info=json.dumps(info), **{f"wx_{k}": v for k, v in wx.items()})
    tmp.rename(OUT / f"{name}.npz")
    return "built"


def main():
    warnings.filterwarnings("ignore")
    fires = {}
    for s in shapefile.Reader(str(L2), encoding="latin1").iterShapeRecords():
        fires.setdefault(s.record["fname"], []).append((s.record.as_dict(), outline(s)))

    def work(name):
        try:
            found = one(name, fires[name])
        except Exception as e:  # reported and listed, a rerun tries again
            found = f"failed: {type(e).__name__}: {e}"[:200]
        print(name, found, flush=True)
        return found

    with ThreadPoolExecutor(3) as pool:
        result = dict(zip(sorted(fires), pool.map(work, sorted(fires))))
    files = {p.stem: sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob("*.npz"))}
    (OUT / "manifest.json").write_text(json.dumps({"skipped": {k: v for k, v in result.items() if v not in ("built", "kept")},
                                                   "files": files}, indent=1))
    print(len(files), "fires on disk")


if __name__ == "__main__":
    main()
