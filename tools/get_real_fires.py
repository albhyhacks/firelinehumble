"""Build the maps of two real Portuguese fires, once, online: python tools/get_real_fires.py

Needs rasterio, pyshp, pyproj and shapely. Writes data/real_fires/. Fireline itself never goes online.
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np
import rasterio
import shapefile
from pyproj import Transformer
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from shapely.geometry import shape

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from fireline.ai import air  # noqa: E402
from fireline.snapshot import LAYERS, N, Snapshot, save  # noqa: E402

CRS, CELL = "EPSG:32629", 100
FIRES = {
    "monchique_2018": {"file": "progression_Monchique_030818_NEW.shp", "start": "2018-08-03 13:30", "maps": ["2018-08-03 17:00", "2018-08-04 01:30"]},
    "vila_real_2022": {"file": "Progression_VilaReal_21082022_v2.shp", "start": "2022-08-21 07:00", "maps": ["2022-08-21 11:40", "2022-08-21 14:30"]}}


def fuel_of(code):
    """CORINE class to our fuel class and plant cover. Assumed, and fixed before the first score."""
    if code[0] in "45" or code.startswith("1") or code in ("331", "332", "335"):
        return 0, 0.0          # built-up, water, bare
    if code in ("311", "312", "313"):
        return 4, 0.75         # eucalypt and pine: plantation
    if code in ("322", "323", "324"):
        return 2, 0.75         # heath, scrub and young woodland: shrub
    return 1, 0.4 if code in ("333", "334") else 0.75  # dry grass and August fields: grass


def ask(url, **q):
    with urlopen(f"{url}?{urlencode(q)}", timeout=120) as r:
        return json.load(r)


def build(name, fire):
    path = next(ROOT.glob(f"datasets/scenarios/physics_validation/**/{fire['file']}"))
    shapes = [(str(s.record["date_hour"]), shape(s.shape.__geo_interface__)) for s in shapefile.Reader(str(path), encoding="latin1").iterShapeRecords()]
    first, maps = [g for t, g in shapes if t == fire["start"]], [[g for t, g in shapes if t == m] for m in fire["maps"]]
    boxes = np.array([g.bounds for g in first + sum(maps, [])])
    x0 = round(((boxes[:, 0].min() + boxes[:, 2].max()) / 2 - N * CELL / 2) / CELL) * CELL
    y1 = round(((boxes[:, 1].min() + boxes[:, 3].max()) / 2 + N * CELL / 2) / CELL) * CELL
    grid, box = from_origin(x0, y1, CELL, CELL), (x0, y1 - N * CELL, x0 + N * CELL, y1)
    draw = lambda g, touch=False: rasterize(g, (N, N), transform=grid, all_touched=touch).astype(bool)

    height = np.full((N, N), np.nan)
    to_deg = Transformer.from_crs(CRS, 4326, always_xy=True)
    lon, lat = to_deg.transform((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    corners = {tuple(int(np.floor(v)) for v in to_deg.transform(x, y)) for x in box[::2] for y in box[1::2]}
    sources = []
    for w, n in corners:
        tile = f"Copernicus_DSM_COG_10_N{n:02}_00_W{-w:03}_00_DEM"
        sources.append(f"https://copernicus-dem-30m.s3.amazonaws.com/{tile}/{tile}.tif")
        part = np.full((N, N), np.nan)
        with rasterio.open(sources[-1]) as src:
            reproject(rasterio.band(src, 1), part, dst_transform=grid, dst_crs=CRS, dst_nodata=np.nan, resampling=Resampling.average)
        height = np.where(np.isnan(height), part, height)

    url = "https://image.discomap.eea.europa.eu/arcgis/rest/services/Corine/CLC2018_WM/MapServer/0/query"
    land = ask(url, where="1=1", geometry=",".join(map(str, box)), geometryType="esriGeometryEnvelope", inSR=32629, outSR=32629, outFields="Code_18", f="geojson")
    assert land["features"] and not land.get("exceededTransferLimit"), "land cover is incomplete"
    sources.append(url)
    codes = rasterize([(f["geometry"], int(f["properties"]["Code_18"])) for f in land["features"]], (N, N), transform=grid, dtype="int32")
    assert (codes > 0).all(), "land cover has gaps"
    fuel, density = (np.vectorize(lambda c, k=k: fuel_of(str(c))[k])(codes) for k in (0, 1))

    start = datetime.fromisoformat(fire["start"])
    url = "https://archive-api.open-meteo.com/v1/archive"
    air_now = ask(url, latitude=round(lat, 4), longitude=round(lon, 4), start_date=f"{start:%Y-%m-%d}", end_date=fire["maps"][-1][:10], models="era5",
                  hourly="temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m", wind_speed_unit="ms", timezone="Europe/Lisbon")
    sources.append(url)
    h = air_now["hourly"]
    minute = np.array([(datetime.fromisoformat(t) - start).total_seconds() / 60 for t in h["time"]])
    k = np.flatnonzero(minute > -60)
    a = np.radians(np.array(h["wind_direction_10m"], float)[k])
    wind = -np.array(h["wind_speed_10m"], float)[k, None] * np.c_[np.sin(a), np.cos(a)]
    moisture = air(h["temperature_2m"][k[0]], h["relative_humidity_2m"][k[0]], air_now["elevation"], height)[2]

    burning = draw(first, True) & (fuel > 0)
    snap = Snapshot(elevation=height, fuel=fuel, density=density, moisture=np.clip(moisture, 0.01, 1), blocked=fuel == 0, value=np.ones((N, N)),
                    wind_time=np.maximum(minute[k], 0), wind_uv=wind, ignition=np.argwhere(burning), units=[],
                    labels={**{k: "modelled" for k in LAYERS}, "elevation": "observed", "fuel": "observed", "ignition": "observed"},
                    about=f"{name}: PT-FireSprd v2.0 (Benali et al., CC BY 4.0), Copernicus DEM, CORINE Land Cover 2018 (EEA), ERA5 through Open-Meteo")
    out = ROOT / "data" / "real_fires"
    out.mkdir(parents=True, exist_ok=True)
    save(snap, out / name)
    seen, real = burning.copy(), []
    for g in maps:
        seen = seen | draw(g)
        real.append(seen)
    minutes = [int((datetime.fromisoformat(m) - start).total_seconds() / 60) for m in fire["maps"]]
    np.savez_compressed(out / f"{name}_mapped.npz", burned=np.array(real), minute=minutes)
    (out / f"{name}_sources.json").write_text(json.dumps({"x0": x0, "y1": y1, "crs": CRS, "start": fire["start"], "maps": fire["maps"], "sources": sources}, indent=1))
    print(name, "burned ha", [int(r.sum()) for r in real], "minutes", minutes, "fuel shares", np.bincount(fuel.ravel(), minlength=6) / N ** 2,
          "wind m/s", np.hypot(*wind.T)[:6].round(1), "from", np.array(h["wind_direction_10m"])[k][:6], "moisture", moisture.mean().round(3), "start cells", burning.sum())


for item in FIRES.items():
    build(*item)
