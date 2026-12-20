"""Download the open data for the Nilgiris map and its fire history. Needs the internet, run once.

uv run --no-project --with-requirements requirements.txt --with rasterio python tools/get_nilgiris.py fires weather land roads table history layers

Results go to data/nilgiris with a manifest of sources, licences and checksums.
Fireline itself never runs this and never needs the internet.
"""
import csv
import hashlib
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OUT = Path(__file__).parent.parent / "data" / "nilgiris"
GRID = (682300, 1258700, 688700, 1265100)  # metres in EPSG:32643: west, south, east, north, 64 x 64 cells of 100 m
REGION = (76.35, 11.10, 77.15, 11.85)      # degrees: west, south, east, north
YEARS = range(2012, 2026)
OOTY_DAY = "2024-03-31"  # the driest afternoon of March 2024, see layers()
AGENT = {"User-Agent": "Mozilla/5.0 (open data download)"}


def note(name, **facts):
    """Add one file to the manifest."""
    path = OUT / "manifest.json"
    manifest = json.loads(path.read_text()) if path.exists() else {}
    manifest[name] = {**facts, "acquired_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
                      "sha256": hashlib.sha256((OUT / name).read_bytes()).hexdigest()}
    path.write_text(json.dumps(manifest, indent=1, sort_keys=True))


def patiently(work, tries=6):
    for k in range(tries):
        try:
            return work()
        except (OSError, ValueError) as e:  # HTTPError is an OSError
            if k == tries - 1:
                raise
            busy = isinstance(e, HTTPError) and e.code == 429
            print(f"  retry {k + 1}: {e}", flush=True)
            time.sleep(61 if busy else 5 * 2 ** k)


def fires():
    """VIIRS detections in the region, one country file per year, filtered while it streams."""
    west, south, east, north = REGION

    def year(y):
        url = f"https://firms.modaps.eosdis.nasa.gov/data/country/viirs-snpp/{y}/viirs-snpp_{y}_India.csv"

        def work():
            with urlopen(Request(url, headers=AGENT), timeout=120) as reply:
                want, got, whole, keep = int(reply.headers.get("Content-Length") or 0), 0, hashlib.sha256(), []
                head = None
                for line in reply:
                    got += len(line)
                    whole.update(line)
                    row = line.decode().rstrip("\r\n").split(",")
                    if head is None:
                        head = row
                        a, b = head.index("latitude"), head.index("longitude")
                    elif south <= float(row[a]) <= north and west <= float(row[b]) <= east:
                        keep.append(row)
                if want and got != want:
                    raise OSError(f"{y}: got {got} of {want} bytes")
            print(f"  {y}: {len(keep)} detections in the region, from {got / 1e6:.0f} MB", flush=True)
            return head, keep, {"url": url, "bytes": got, "sha256": whole.hexdigest()}
        return patiently(work)

    with ThreadPoolExecutor(3) as pool:
        years = list(pool.map(year, YEARS))
    head = years[0][0]
    with open(OUT / "detections.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(head)
        for h, keep, _ in years:
            out.writerows([row[h.index(name)] for name in head] for row in keep)
    note("detections.csv", producer="NASA FIRMS, VIIRS S-NPP 375 m, yearly country files", licence="NASA open data, cite FIRMS",
         sources=[s for _, _, s in years], steps="kept rows inside the region box", region=REGION)


def weather():
    """ERA5 through Open-Meteo: daily values for the region's grid points, and hourly wind for one month at Ooty."""
    base = "https://archive-api.open-meteo.com/v1/archive?"
    same = {"models": "era5", "wind_speed_unit": "ms", "timezone": "Asia/Kolkata"}
    names = ["temperature_2m_max", "relative_humidity_2m_min", "wind_speed_10m_max", "precipitation_sum", "cloud_cover_mean"]
    get = lambda q: patiently(lambda: json.loads(urlopen(Request(base + urlencode({**same, **q}), headers=AGENT), timeout=120).read()))
    lons, rows = (76.25, 76.5, 76.75, 77.0, 77.25), []
    many = lambda values: ",".join(map(str, values))
    for lat in (11.0, 11.25, 11.5, 11.75):
        for y in YEARS:  # from November, so dry spells that began before January are counted
            began = time.time()
            found = get({"latitude": many([lat] * len(lons)), "longitude": many(lons), "elevation": many(["nan"] * len(lons)),
                         "start_date": f"{y - 1}-11-01", "end_date": f"{y}-05-31", "daily": ",".join(names)})
            for lon, d in zip(lons, found):
                day = d["daily"]
                rows += [[lat, lon, d["elevation"], t, *(day[n][k] for n in names)] for k, t in enumerate(day["time"])]
            time.sleep(max(0, 8 - (time.time() - began)))  # stay under the free limit of 600 calls a minute
        print(f"  weather at {lat} N: {len(rows)} rows so far", flush=True)
    with open(OUT / "weather_daily.csv", "w", newline="") as f:
        csv.writer(f).writerows([["latitude", "longitude", "grid_height_m", "date", *names], *rows])
    credit = {"producer": "ERA5 (ECMWF, Copernicus Climate Change Service) through Open-Meteo, 0.25 degree grid",
              "licence": "CC BY 4.0, free service for non-commercial use"}
    note("weather_daily.csv", **credit, url=base, steps="November to May, 2012 to 2025, local days, no height correction")
    month = get({"latitude": 11.41, "longitude": 76.70, "elevation": "nan", "start_date": "2024-03-01", "end_date": "2024-03-31",
                 "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,precipitation"})
    (OUT / "weather_march_2024.json").write_text(json.dumps(month))
    note("weather_march_2024.json", **credit, url=base, steps="as received")


def region_grid():
    """Top left corner and size of the region in 100 m cells that line up with GRID."""
    from rasterio.warp import transform_bounds
    west, south, east, north = transform_bounds("EPSG:4326", "EPSG:32643", *REGION)
    x0, y1 = int(west // 100 * 100), int(-(-north // 100) * 100)
    return x0, y1, int(-(-(east - x0) // 100)), int(-(-(y1 - south) // 100))


def land():
    """Heights, land cover and dry-season greenness: native crops around Ooty, 100 m layers for the region."""
    import numpy as np
    import rasterio
    from rasterio.merge import merge
    from rasterio.transform import from_origin
    from rasterio.warp import Resampling, reproject
    from rasterio.windows import from_bounds

    aoi = (76.65, 11.36, 76.75, 11.46)
    wider = (REGION[0] - 0.02, REGION[1] - 0.02, REGION[2] + 0.02, REGION[3] + 0.02)  # so the turned grid has no empty corners
    tile = "Copernicus_DSM_COG_10_N11_00_E0{0}_00_DEM"
    dem = [f"https://copernicus-dem-30m.s3.amazonaws.com/{tile}/{tile}.tif".format(e) for e in (76, 77)]
    cover = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N09E075_Map.tif"
    x0, y1, wide, high = region_grid()
    to = {"dst_transform": from_origin(x0, y1, 100, 100), "dst_crs": "EPSG:32643", "resampling": Resampling.average}

    def cut(url, box, name=None):
        with rasterio.open("/vsicurl/" + url) as d:
            w = from_bounds(*box, d.transform).round_offsets().round_lengths()
            a, where = d.read(1, window=w), d.window_transform(w)
            if name:
                with rasterio.open(OUT / name, "w", driver="GTiff", width=a.shape[1], height=a.shape[0], count=1, dtype=a.dtype,
                                   crs=d.crs, transform=where, nodata=d.nodata, compress="deflate") as out:
                    out.write(a, 1)
            return a, where, d.crs

    def to_100m(a, where, crs):
        out = np.full((high, wide), np.nan, np.float32)
        reproject(a.astype(np.float32), out, src_transform=where, src_crs=crs, dst_nodata=np.nan, **to)
        return out

    calm = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_MAX_RETRY": 6, "GDAL_HTTP_RETRY_DELAY": 3}

    def greenness(item):
        """NDVI of one scene on the region's 100 m cells, nan under cloud and outside the scene."""
        band = {}
        with rasterio.Env(**calm):
            for key, level in (("red", 2), ("nir", 2), ("scl", 1)):  # 80 m overviews are enough for 100 m cells
                asset = item["assets"][key]
                with rasterio.open("/vsicurl/" + asset["href"], overview_level=level) as d:
                    out = np.zeros((high, wide), np.float32)
                    reproject(rasterio.band(d, 1), out, **{**to, "resampling": Resampling.nearest if key == "scl" else Resampling.average})
                shift = 0 if item["properties"].get("earthsearch:boa_offset_applied") else asset.get("raster:bands", [{}])[0].get("offset", 0)
                band[key] = out if key == "scl" else np.where(out > 0, out * 1e-4 + shift, np.nan)
        clear = np.isin(band["scl"], (4, 5, 6))
        print(f"  {item['id']}: {clear.mean():.0%} of the region clear", flush=True)
        return np.where(clear, (band["nir"] - band["red"]) / (band["nir"] + band["red"]), np.nan)

    with rasterio.Env(**calm):
        cut(dem[0], aoi, "elevation.tif")
        note("elevation.tif", url=dem[0], producer="Copernicus DEM GLO-30, surface heights in metres (EGM2008)", steps="cropped",
             licence="Free with notice: produced using Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH "
                     "2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved")
        cut(cover, aoi, "landcover.tif")
        note("landcover.tif", url=cover, producer="ESA WorldCover 10 m 2021 v200", steps="cropped",
             licence="CC BY 4.0, (c) ESA WorldCover project 2021, contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium")
        print("  native crops saved", flush=True)
        parts = [rasterio.open("/vsicurl/" + u) for u in dem]
        heights, where = merge(parts, bounds=wider)
        layers = {"height_m": np.rint(to_100m(heights[0], where, parts[0].crs)).astype(np.int16)}
        a, where, crs = cut(cover, wider)
        for name, codes in {"tree": [10], "shrub": [20], "grass": [30, 90], "crop": [40], "built": [50], "bare": [60], "water": [80]}.items():
            layers[name] = np.rint(100 * np.nan_to_num(to_100m(np.isin(a, codes), where, crs))).astype(np.uint8)
        print("  heights and land cover for the region:", {k: round(float(v.mean()), 1) for k, v in layers.items()}, flush=True)

        # Greenness in February and March of years before the test years, to tell leafless forest from evergreen.
        scenes = {}
        for y in (2019, 2020, 2021):
            ask = {"collections": ["sentinel-2-l2a"], "bbox": REGION, "datetime": f"{y}-02-01T00:00:00Z/{y}-03-31T23:59:59Z",
                   "query": {"eo:cloud_cover": {"lt": 20}}, "limit": 200}
            found = patiently(lambda: json.loads(urlopen(Request("https://earth-search.aws.element84.com/v1/search", json.dumps(ask).encode(),
                                                                 {**AGENT, "Content-Type": "application/json"}), timeout=90).read()))
            for item in sorted(found["features"], key=lambda f: f["properties"]["eo:cloud_cover"]):
                scenes.setdefault((y, item["id"].split("_")[1]), item)  # the clearest scene per tile and year
        with ThreadPoolExecutor(4) as pool:
            stack = list(pool.map(greenness, (item for _, item in sorted(scenes.items()))))
        green = np.nanmedian(stack, axis=0)
        layers["greenness"] = np.where(np.isfinite(green), np.rint(100 * np.clip(green, -1, 1)), -128).astype(np.int8)
    (OUT / "region").mkdir(exist_ok=True)
    np.savez_compressed(OUT / "region" / "land.npz", x0=x0, y1=y1, **layers)
    note("region/land.npz", sources=[*dem, cover, *(i["id"] for i in scenes.values())], steps="averaged to 100 m cells, EPSG:32643",
         producer="Copernicus DEM, ESA WorldCover 2021, Sentinel-2 L2A (Copernicus) from Element 84 on AWS", licence="as for the crops; Copernicus open data")


def roads():
    """OpenStreetMap roads and tracks as distance to the nearest one, and fire stations."""
    import numpy as np
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from rasterio.warp import transform
    from scipy.ndimage import distance_transform_edt

    west, south, east, north = REGION
    box = f"({south},{west},{north},{east})"
    kinds = "motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|track|road"
    ask = (f'[out:json][timeout:240];(way[highway~"^({kinds})(_link)?$"]{box};);out skel geom qt;'
           f'(nwr[amenity=fire_station]{box};);out center tags;')
    servers = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter",
               "https://overpass.kumi.systems/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter"]
    found, used = None, None
    for k in range(24):  # the public servers are often full, so take turns with a pause
        used = servers[k % len(servers)]
        try:
            with urlopen(Request(used, urlencode({"data": ask}).encode(), AGENT), timeout=300) as reply:
                found = json.loads(reply.read())
            if "remark" in found or not found["elements"]:
                raise ValueError(found.get("remark", "nothing found"))
            break
        except (OSError, ValueError) as e:
            print(f"  {used.split('/')[2]}: {str(e)[:120]}", flush=True)
            found = None
            time.sleep(15)
    if not found:
        raise SystemExit("no OpenStreetMap server answered")
    ways = [e for e in found["elements"] if e["type"] == "way" and "geometry" in e]
    x0, y1, wide, high = region_grid()
    lines = []
    for w in ways:
        xs, ys = transform("EPSG:4326", "EPSG:32643", [p["lon"] for p in w["geometry"]], [p["lat"] for p in w["geometry"]])
        if len(xs) > 1:
            lines.append({"type": "LineString", "coordinates": list(zip(xs, ys))})
    on_road = rasterize(lines, (high, wide), transform=from_origin(x0, y1, 100, 100), all_touched=True, dtype=np.uint8)
    far = np.minimum(distance_transform_edt(on_road == 0) * 100, 65000).astype(np.uint16)
    stations = [{"name": e.get("tags", {}).get("name", "fire station"), "lat": e.get("lat") or e["center"]["lat"], "lon": e.get("lon") or e["center"]["lon"]}
                for e in found["elements"] if e.get("tags", {}).get("amenity") == "fire_station"]
    (OUT / "region").mkdir(exist_ok=True)
    np.savez_compressed(OUT / "region" / "roads.npz", x0=x0, y1=y1, road_m=far)
    (OUT / "fire_stations.json").write_text(json.dumps(stations, indent=1))
    facts = {"url": used, "producer": "OpenStreetMap contributors", "licence": "ODbL 1.0, (c) OpenStreetMap contributors"}
    note("region/roads.npz", **facts, steps=f"{len(ways)} roads and tracks drawn on 100 m cells, then distance to the nearest")
    note("fire_stations.json", **facts, steps="name and position only")
    print(f"  {len(ways)} roads, {on_road.mean():.0%} of cells touch one; {len(stations)} fire stations", flush=True)


DRY = 0.45  # less dry-season greenness than this: forest without leaves, fields without a crop


def fuel_classes(land):
    """Fuel class per 100 m cell from land cover and greenness. These rules are assumptions, see data/nilgiris/README.md."""
    import numpy as np
    dry = (land["greenness"] != -128) & (land["greenness"] < 100 * DRY)
    tree, crop = land["tree"].astype(int), land["crop"].astype(int)
    return np.stack([land["built"].astype(int) + land["bare"] + land["water"], land["grass"] + crop * dry, land["shrub"],
                     tree * dry, tree * ~dry, crop * ~dry]).argmax(axis=0)


def table():
    """Detected fires and random other cells and days, with their features, for python -m fireline.ai."""
    import numpy as np
    import pandas as pd
    from rasterio.warp import transform
    from scipy.spatial import cKDTree
    from sklearn.cluster import DBSCAN
    sys.path.insert(0, str(OUT.parent.parent))
    from fireline.ai import C, FEATURES, FUELS, TABLE, air, ground

    land, roads = np.load(OUT / "region" / "land.npz"), np.load(OUT / "region" / "roads.npz")
    x0, y1, height = int(land["x0"]), int(land["y1"]), land["height_m"].astype(float)
    fuel = fuel_classes(land)
    cover = sum(land[k].astype(float) for k in ("tree", "shrub", "grass", "crop")) / 100
    fixed = ground(height, fuel, np.clip(cover, 0, 1), roads["road_m"].astype(float))
    high, wide = height.shape
    cols, rows = np.meshgrid(x0 + 100 * (np.arange(wide) + 0.5), y1 - 100 * (np.arange(high) + 0.5))
    lon, lat = (np.array(v).reshape(high, wide) for v in transform("EPSG:32643", "EPSG:4326", cols.ravel(), rows.ravel()))

    # Weather per grid point and day, with the dry days before it.
    w = pd.read_csv(OUT / "weather_daily.csv", parse_dates=["date"]).sort_values(["latitude", "longitude", "date"])
    w["day"] = (w["date"] - pd.Timestamp("1970-01-01")).dt.days
    new_spell = (w["precipitation_sum"] >= C["rain_mm"]) | (w.groupby(["latitude", "longitude"])["day"].diff() != 1)
    w["dry_days"] = w.groupby(new_spell.cumsum()).cumcount()
    w = w.set_index(["latitude", "longitude", "day"])
    lats, lons = (np.sort(w.index.unique(k).to_numpy()) for k in (0, 1))
    near_lat, near_lon = lats[np.abs(lat[..., None] - lats).argmin(-1)], lons[np.abs(lon[..., None] - lons).argmin(-1)]

    def features(r, c, day):
        d = w.reindex(pd.MultiIndex.from_arrays([near_lat[r, c], near_lon[r, c], day]))
        t, h, moist = air(d["temperature_2m_max"].to_numpy(), d["relative_humidity_2m_min"].to_numpy(), d["grid_height_m"].to_numpy(), height[r, c])
        have = {"temp_c": t, "humidity": h, "moisture": moist, "dry_days": d["dry_days"].to_numpy(), "wind_speed": d["wind_speed_10m_max"].to_numpy(),
                **{k: v[r, c] for k, v in fixed.items()}}
        seen = d["cloud_cover_mean"].to_numpy() < C["cloud_max"]
        return np.stack([have[f] for f in FEATURES], axis=1), seen & np.isfinite(t)

    f = pd.read_csv(OUT / "detections.csv", dtype={"acq_time": str})
    total = len(f)
    f = f[(f["type"] == 0) & f["confidence"].isin(["n", "h"])]
    when = pd.to_datetime(f["acq_date"] + " " + f["acq_time"].str.zfill(4), format="%Y-%m-%d %H%M") + pd.Timedelta(hours=5.5)
    f = f.assign(t=(when - pd.Timestamp("1970-01-01")) / pd.Timedelta(days=1), year=when.dt.year, month=when.dt.month)
    x, y = (np.array(v) for v in transform("EPSG:4326", "EPSG:32643", f["longitude"].tolist(), f["latitude"].tolist()))
    f = f.assign(r=((y1 - y) // 100).astype(int), c=((x - x0) // 100).astype(int), x=x, y=y)
    same, away = C["same_fire"], C["keep_away"]
    f["fire"] = DBSCAN(eps=1, min_samples=1, metric="chebyshev").fit_predict(
        np.c_[f["x"] / (1000 * same["km"]), f["y"] / (1000 * same["km"]), f["t"] / same["days"]])
    first = f.sort_values(["t", "frp"], ascending=[True, False]).groupby("fire").first()
    lo, hi = C["months"]
    first = first[first["month"].between(lo, hi) & first["r"].between(0, high - 1) & first["c"].between(0, wide - 1)]
    kept = first[fuel[first["r"], first["c"]] > 0]
    r, c, day = kept["r"].to_numpy(), kept["c"].to_numpy(), kept["t"].to_numpy().astype(int)
    px, seen = features(r, c, day)
    print(f"  {total} detections, {len(f)} vegetation fires of nominal or high confidence, {f['fire'].nunique()} separate fires, "
          f"{len(first)} in months {lo}-{hi}, {len(kept)} on land that burns, {seen.sum()} on days with less than {C['cloud_max']:g}% cloud")
    xs, found, years, days = [px[seen]], [np.ones(seen.sum(), bool)], [kept["year"].to_numpy()[seen]], [day[seen]]

    west, south, east, north = REGION  # detections were only kept inside this box
    burns = np.argwhere((fuel > 0) & (lon > west) & (lon < east) & (lat > south) & (lat < north))
    rng, cell_days = np.random.default_rng(0), []
    tree = cKDTree(np.c_[f["x"] / (1000 * away["km"]), f["y"] / (1000 * away["km"]), f["t"] / away["days"]])
    for y in YEARS:
        want = int(C["cell_days_per_detection"] * (years[0] == y).sum())
        start, end = (int(pd.Timestamp(d).timestamp() // 86400) for d in (f"{y}-{lo:02}-01", pd.Timestamp(y, hi, 1) + pd.offsets.MonthEnd(1)))
        n = max(3 * want, 1000)
        r, c = burns[rng.integers(0, len(burns), n)].T
        day = rng.integers(start, end + 1, n)
        ux, seen = features(r, c, day)
        here = np.c_[(x0 + 100 * (c + 0.5)) / (1000 * away["km"]), (y1 - 100 * (r + 0.5)) / (1000 * away["km"]), (day + 0.5) / away["days"]]
        ok = seen & np.isinf(tree.query(here, p=np.inf, distance_upper_bound=1)[0])
        cell_days.append(len(burns) * (end + 1 - start) * ok.mean())
        ux, day = ux[ok][:want], day[ok][:want]
        xs.append(ux); found.append(np.zeros(len(ux), bool)); years.append(np.full(len(ux), y)); days.append(day)
        print(f"  {y}: {(years[0] == y).sum()} fires, {len(ux)} random cells and days, {ok.mean():.0%} of them usable", flush=True)
    x = np.concatenate(xs)
    x = np.column_stack([np.round(x[:, k], {"moisture": 4, "density": 3, "road_m": 0, "dry_days": 0}.get(name, 2))
                         for k, name in enumerate(FEATURES)])
    np.savez_compressed(TABLE, x=x.astype(np.float32), found=np.concatenate(found), year=np.concatenate(years).astype(np.int16),
                        day=np.concatenate(days).astype(np.int32), years=np.array(list(YEARS)), cell_days=np.array(cell_days), features=np.array(FEATURES))
    shares = {name: round(float((fuel == k).mean()), 3) for k, name in {0: "cannot burn", **FUELS}.items()}
    print("  fuel shares of the region:", shares)
    note("ignition.npz", producer="made by this script from the files above", licence="as for the sources", fuel_shares=shares,
         steps="first detection of each fire, and random cells and days that were not near one")


def history():
    """Table for python -m fireline.ai_region, with fire history, and the same inputs for every cell of the Ooty map."""
    import numpy as np
    import pandas as pd
    from rasterio.warp import transform
    from scipy.ndimage import uniform_filter
    from scipy.spatial import cKDTree
    from sklearn.cluster import DBSCAN
    sys.path.insert(0, str(OUT.parent.parent))
    from fireline.ai import C, air, ground
    from fireline.ai_region import FEATURES, INPUTS, TABLE, past_fires, recent_fires
    from fireline.snapshot import load
    R = C["region"]

    land, roads = np.load(OUT / "region" / "land.npz"), np.load(OUT / "region" / "roads.npz")
    x0, y1, height, fuel = int(land["x0"]), int(land["y1"]), land["height_m"].astype(float), fuel_classes(land)
    around = lambda a, cells: uniform_filter(np.asarray(a, float), cells, mode="nearest")
    cover = np.clip(sum(land[k].astype(float) for k in ("tree", "shrub", "grass", "crop")) / 100, 0, 1)
    smooth = around(height, 5)
    down, right = np.gradient(smooth, 100)
    fixed = {**ground(height, fuel, cover, roads["road_m"].astype(float)), "height": height, "built_2km": around(land["built"], 21),
             "greenness": around(np.where(land["greenness"] == -128, 50, land["greenness"]), 5), "crop_1km": around(land["crop"], 11),
             "tree_1km": around(land["tree"], 11), "relief": smooth - around(height, 21), "slope_north": down, "slope_east": right}
    high, wide = height.shape
    cols, rows = np.meshgrid(x0 + 100 * (np.arange(wide) + 0.5), y1 - 100 * (np.arange(high) + 0.5))
    lon, lat = (np.array(v).reshape(high, wide) for v in transform("EPSG:32643", "EPSG:4326", cols.ravel(), rows.ravel()))

    w = pd.read_csv(OUT / "weather_daily.csv", parse_dates=["date"]).sort_values(["latitude", "longitude", "date"])
    w["day"] = (w["date"] - pd.Timestamp("1970-01-01")).dt.days
    new_season = w.groupby(["latitude", "longitude"])["day"].diff() != 1
    w["dry_days"] = w.groupby((new_season | (w["precipitation_sum"] >= C["rain_mm"])).cumsum()).cumcount()
    t = w["temperature_2m_max"]  # how much more water the air could hold, kPa (Tetens)
    w["vpd"] = 0.6108 * np.exp(17.27 * t / (t + 237.3)) * (1 - w["relative_humidity_2m_min"] / 100)
    season = w.groupby(new_season.cumsum())
    for n in (7, 30, 90):  # up to and including the day, never across the gap between two seasons
        w[f"rain_{n}"] = season["precipitation_sum"].transform(lambda s: s.rolling(n, min_periods=1).sum())
        w[f"vpd_{n}"] = season["vpd"].transform(lambda s: s.rolling(n, min_periods=1).mean())
    w = w.set_index(["latitude", "longitude", "day"])
    lats, lons = (np.sort(w.index.unique(k).to_numpy()) for k in (0, 1))
    near_lat, near_lon = lats[np.abs(lat[..., None] - lats).argmin(-1)], lons[np.abs(lon[..., None] - lons).argmin(-1)]

    f = pd.read_csv(OUT / "detections.csv", dtype={"acq_time": str})
    f = f[(f["type"] == 0) & f["confidence"].isin(["n", "h"])]
    when = pd.to_datetime(f["acq_date"] + " " + f["acq_time"].str.zfill(4), format="%Y-%m-%d %H%M") + pd.Timedelta(hours=5.5)
    x, y = (np.array(v) for v in transform("EPSG:4326", "EPSG:32643", f["longitude"].tolist(), f["latitude"].tolist()))
    f = f.assign(t=(when - pd.Timestamp("1970-01-01")) / pd.Timedelta(days=1), year=when.dt.year, month=when.dt.month, x=x, y=y,
                 r=((y1 - y) // 100).astype(int), c=((x - x0) // 100).astype(int))
    same = C["same_fire"]
    f["fire"] = DBSCAN(eps=1, min_samples=1, metric="chebyshev").fit_predict(
        np.c_[f["x"] / (1000 * same["km"]), f["y"] / (1000 * same["km"]), f["t"] / same["days"]])
    first = f.sort_values(["t", "frp"], ascending=[True, False]).groupby("fire").first().reset_index()
    fires = {k: first[k].to_numpy() for k in ("x", "y", "t", "year")}
    spots, seen_at, fire_id = f[["x", "y"]].to_numpy(), f["t"].to_numpy(), f["fire"].to_numpy()
    tree = cKDTree(spots)

    def inputs(r, c, day):
        d = w.reindex(pd.MultiIndex.from_arrays([near_lat[r, c], near_lon[r, c], day]))
        x, y, date = x0 + 100 * (c + 0.5), y1 - 100 * (r + 0.5), pd.to_datetime(day, unit="D")
        temp, humid, moist = air(d["temperature_2m_max"].to_numpy(), d["relative_humidity_2m_min"].to_numpy(), d["grid_height_m"].to_numpy(), height[r, c])
        have = {**{k: v[r, c] for k, v in fixed.items()}, "temp_c": temp, "humidity": humid, "moisture": moist, "wind_speed": d["wind_speed_10m_max"].to_numpy(),
                **{k: d[k].to_numpy() for k in ("dry_days", "vpd", *(f"{a}_{n}" for a in ("rain", "vpd") for n in (7, 30, 90)))},
                "day_of_year": date.day_of_year.to_numpy(), "weekday": date.day_of_week.to_numpy(),
                **{f"past_{km}km": past_fires(x, y, date.year.to_numpy(), fires, km) for km in (1, 3, 8)},
                "recent_region": recent_fires(x, y, day, fires), "recent_5km": recent_fires(x, y, day, fires, 5)}
        return np.stack([have[k] for k in FEATURES], axis=1), (d["cloud_cover_mean"].to_numpy() < C["cloud_max"]) & np.isfinite(temp)

    def fresh(x, y, t, own=None):
        """No detection of another fire within 2 km in the 30 days before."""
        out = np.ones(len(x), bool)
        for i, near in enumerate(tree.query_ball_point(np.c_[x, y], 1000 * R["fresh"]["km"])):
            ago = t[i] - seen_at[near]
            out[i] = not ((ago > 0) & (ago < R["fresh"]["days"]) & (True if own is None else fire_id[near] != own[i])).any()
        return out

    lo, hi = C["months"]
    west, south, east, north = REGION
    k = first[first["month"].between(lo, hi) & first["r"].between(0, high - 1) & first["c"].between(0, wide - 1)]
    k = k[fuel[k["r"], k["c"]] > 0]
    total, k = len(k), k[fresh(*(k[n].to_numpy() for n in ("x", "y", "t", "fire")))]
    day = k["t"].to_numpy().astype(int)
    px, ok = inputs(k["r"].to_numpy(), k["c"].to_numpy(), day)
    print(f"  {total} fires on land that burns, {len(k)} fresh, {ok.sum()} of them on days with less than {C['cloud_max']:g}% cloud")
    parts = [(px[ok], np.ones(ok.sum(), bool), k["year"].to_numpy()[ok], day[ok], np.ones(ok.sum()))]

    burns, rng, itself = np.argwhere((fuel > 0) & (lon > west) & (lon < east) & (lat > south) & (lat < north)), np.random.default_rng(0), R["itself"]
    for y in YEARS:
        start, end = (int(pd.Timestamp(d).timestamp() // 86400) for d in (f"{y}-{lo:02}-01", pd.Timestamp(y, hi, 1) + pd.offsets.MonthEnd(1)))
        n = 3 * R["random_per_year"]
        r, c = burns[rng.integers(0, len(burns), n)].T
        day = rng.integers(start, end + 1, n)
        x, yy = x0 + 100 * (c + 0.5), y1 - 100 * (r + 0.5)
        ok = fresh(x, yy, day)
        for i, near in enumerate(tree.query_ball_point(np.c_[x, yy], 1000 * itself["km"])):
            ok[i] &= not (np.abs(seen_at[near] - day[i] - 0.5) < itself["days"]).any()
        ux, seen = np.full((n, len(FEATURES)), np.nan), np.zeros(n, bool)
        ux[ok], seen[ok] = inputs(r[ok], c[ok], day[ok])
        usable = np.flatnonzero(ok & seen)
        take = usable[:R["random_per_year"]]
        stands_for = len(burns) * (end + 1 - start) * len(usable) / n / len(take)
        parts.append((ux[take], np.zeros(len(take), bool), np.full(len(take), y), day[take], np.full(len(take), stands_for)))
        mine = parts[0][2] == y
        print(f"  {y}: {mine.sum()} fires, {len(take)} random cells and days, {len(usable) / n:.0%} usable", flush=True)
    x, found, year, day, stands_for = (np.concatenate(v) for v in zip(*parts))
    np.savez_compressed(TABLE, x=x.astype(np.float32), found=found, year=year.astype(np.int16), day=day.astype(np.int32),
                        stands_for=stands_for, features=np.array(FEATURES))
    note(TABLE.name, producer="made by this script from the files above", licence="as for the sources",
         steps="first detection of each fresh fire, and random cells and days that could have had one")

    # The Ooty map on its own day. Its fire history ends before that day, like every row of the table.
    snap = load(OUT.parent / "ooty.npz")
    r, c = (v.ravel() for v in np.mgrid[:64, :64])
    r, c = r + (y1 - GRID[3]) // 100, c + (GRID[0] - x0) // 100
    ox, _ = inputs(r, c, np.full(len(r), int(pd.Timestamp(OOTY_DAY).timestamp() // 86400)))
    assert np.isfinite(ox).all() and np.isfinite(x).all()
    np.savez_compressed(INPUTS, x=ox.astype(np.float32), elevation=snap.elevation)


def layers():
    """What the Ooty map needs and no single file holds: plant cover, dead fuel moisture, land value, road distance."""
    import numpy as np
    import pandas as pd
    import rasterio
    from rasterio.transform import from_origin
    sys.path.insert(0, str(OUT.parent.parent))
    from fireline import CONFIG
    from fireline.ai import air

    land, roads = np.load(OUT / "region" / "land.npz"), np.load(OUT / "region" / "roads.npz")
    r0, c0, n = (int(land["y1"]) - GRID[3]) // 100, (GRID[0] - int(land["x0"])) // 100, 64
    cut = lambda a: a[r0:r0 + n, c0:c0 + n].astype(float)

    # The day is picked by a rule, not by how the fire turns out: the driest afternoon of March 2024.
    month = json.loads((OUT / "weather_march_2024.json").read_text())
    h = pd.DataFrame(month["hourly"])
    h["time"] = pd.to_datetime(h["time"])
    noon = h[h["time"].dt.hour.between(12, 15)].groupby(h["time"].dt.date)[["temperature_2m", "relative_humidity_2m"]].mean()
    day = noon["relative_humidity_2m"].idxmin()
    temp, humid = (round(float(v), 1) for v in noon.loc[day])
    w = pd.read_csv(OUT / "weather_daily.csv")
    w = w[(w["latitude"] == 11.5) & (w["longitude"] == 76.75) & (w["date"] < str(day))].sort_values("date", ascending=False)
    wet = (w["precipitation_sum"] >= CONFIG["ai"]["rain_mm"]).to_numpy()
    dry = int(wet.argmax()) if wet.any() else len(wet)

    _, _, moisture = air(temp, humid, month["elevation"], cut(land["height_m"]))
    cover = np.clip(sum(cut(land[k]) for k in ("tree", "shrub", "grass", "crop")) / 100, 0, 1)
    fuel = fuel_classes({k: land[k][r0:r0 + n, c0:c0 + n] for k in ("built", "bare", "water", "grass", "shrub", "tree", "crop", "greenness")})
    bands = {"density": cover, "moisture": moisture, "value": 1 + 9 * cut(land["built"]) / 100, "road_m": cut(roads["road_m"]), "fuel": fuel}
    with rasterio.open(OUT / "layers.tif", "w", driver="GTiff", width=n, height=n, count=len(bands), dtype="float32", crs="EPSG:32643",
                       transform=from_origin(GRID[0], GRID[3], 100, 100), compress="deflate", interleave="band") as out:
        for k, (name, a) in enumerate(bands.items(), 1):
            out.write(a.astype(np.float32), k)
            out.set_band_description(k, name)
            print(f"  band {k} {name}: {a.min():.3g} to {a.max():.3g}, mean {a.mean():.3g}")
    note("layers.tif", producer="made by this script from the files above", licence="as for the sources, road distance ODbL",
         steps="1 plant cover, 2 equilibrium dead fuel moisture, 3 land value = 1 + 9 x built-up share (assumed), 4 metres to a road, 5 fuel class")
    print(f"  start {day} 11:00 local time; weather: {{temp_c: {temp}, humidity: {humid}, dry_days: {dry}, height_m: {month['elevation']}}}")
    print("  share of each fuel class on the map:", {int(k): round(float((fuel == k).mean()), 3) for k in np.unique(fuel)},
          "| heights", cut(land["height_m"]).min(), "to", cut(land["height_m"]).max())
    f = pd.read_csv(OUT / "detections.csv")
    from fireline.geo import to_utm
    x, y = to_utm(f["longitude"], f["latitude"], 43)
    f["row"], f["col"] = np.floor((GRID[3] - y) / 100), np.floor((x - GRID[0]) / 100)
    here = f[f["row"].between(0, n - 1) & f["col"].between(0, n - 1)]
    print(f"  {len(here)} satellite detections inside the map")
    inner = here[here["row"].between(10, n - 11) & here["col"].between(10, n - 11) & (here["confidence"] != "l")]
    last = inner.sort_values(["acq_date", "acq_time", "frp"]).iloc[-1]
    print(f"  ignition: [[{last['row']:.0f}, {last['col']:.0f}]], the latest detection 1 km or more from the edge, {last['acq_date']}")
    from scipy.ndimage import uniform_filter
    town, crews = uniform_filter(cut(land["built"]), 5), []
    for k in np.argsort(-town.ravel(), kind="stable"):
        r, c = divmod(int(k), n)
        if len(crews) < 6 and all(max(abs(r - a), abs(c - b)) >= 4 for a, b in crews):
            crews.append([r, c])
    print(f"  units: {crews}, the most built-up places, 400 m or more apart")
    print(here[["acq_date", "acq_time", "confidence", "frp", "type", "row", "col"]].to_string(index=False))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for stage in sys.argv[1:]:
        print(stage, flush=True)
        globals()[stage]()
