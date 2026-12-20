"""Build offline visual detail for a matching simulation snapshot."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

import numpy as np
import yaml
from scipy.ndimage import map_coordinates

from .geo import read_geotiff, to_utm

SPAN = 6400
MESH = 224  # 227 vertices per side including walls, within WebGL 16-bit indices
COVER = 640
WORLD_COVER = {10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100}


def lonlat(x, y, zone):
    """Invert the importer's projection on a sparse lattice, then interpolate."""
    lon = zone * 6 - 183 + (x - 500000) / 110000
    lat = y / 110600
    for _ in range(8):
        east, north = to_utm(lon, lat, zone)
        lon = lon + (x - east) / (111320 * np.cos(np.radians(lat)))
        lat = lat + (y - north) / 110600
    east, north = to_utm(lon, lat, zone)
    if np.max(np.hypot(east-x, north-y)) > .01:
        raise ValueError("Grid outside supported northern UTM zone")
    return lon, lat


def sample(path, grid, size, vertices=False, band=1):
    data, left, top, dx, dy, epsg = read_geotiff(path, band)
    zone = int(grid["utm_zone"])
    if not 1 <= zone <= 60 or not dx or not dy:
        raise ValueError(f"{path}: missing or invalid georeferencing")
    t = np.linspace(0, 1, size) if vertices else (np.arange(size)+.5)/size
    if epsg == 4326:
        d = np.linspace(0, SPAN, 33)
        lon, lat = lonlat(grid["xmin"] + d[None, :], grid["ymax"] - d[:, None], zone)
        ij = np.meshgrid(t*32, t*32, indexing="ij")
        x, y = (map_coordinates(a, ij, order=1) for a in (lon, lat))
    elif epsg == 32600 + zone:
        x, y = np.meshgrid(grid["xmin"] + t*SPAN, grid["ymax"] - t*SPAN)
    else:
        raise ValueError(f"{path}: expected EPSG:4326 or EPSG:{32600+zone}, got {epsg}")
    col, row = (x-left)/dx, (top-y)/dy
    if col.min() < -1e-6 or row.min() < -1e-6 or col.max() > data.shape[1]+1e-6 or row.max() > data.shape[0]+1e-6:
        raise ValueError(f"{path}: incomplete coverage of the simulation grid")
    out = map_coordinates(data, [row-.5, col-.5], order=int(vertices), mode="nearest")
    if not np.isfinite(out).all():
        raise ValueError(f"{path}: missing values within the scene")
    return out


def build(snapshot, config, dem, cover, density=None, band=1):
    grid = yaml.safe_load(config.read_text())["grid"]
    if grid.get("cell_m", 100) != 100:
        raise ValueError("Expected 100 m simulation cells")
    z = sample(dem, grid, MESH+1, True)
    classes = sample(cover, grid, COVER)
    if not set(np.unique(classes)) <= WORLD_COVER:
        raise ValueError("Land cover must use ESA WorldCover codes")
    with np.load(snapshot, allow_pickle=False) as snap:
        if snap["elevation"].shape != (64, 64):
            raise ValueError("Expected a 64 by 64 snapshot")
        if density:
            d = sample(density, grid, 64, band=band)
            if not np.allclose(d, snap["density"], atol=.001):
                raise ValueError("Density raster does not match the simulation")
        # Compare area means, allowing for different DEM resampling conventions.
        fine = sample(dem, grid, 256)
        delta = fine.reshape(64,4,64,4).mean(axis=(1,3)) - snap["elevation"]
        rmse = float(np.sqrt(np.mean(delta**2)))
        if not rmse < 12:
            raise ValueError(f"Elevation mismatch with snapshot ({rmse:.2f} m RMSE)")
    return dict(version=1, snapshot=hashlib.sha256(snapshot.read_bytes()).hexdigest(),
                grid=grid, mesh=MESH, width=COVER, rmse=round(rmse, 2),
                elevation=np.round(z, 1).ravel().tolist(),
                cover=base64.b64encode(classes.astype("u1").tobytes()).decode("ascii"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("snapshot", "config", "dem", "cover"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--density", type=Path)
    parser.add_argument("--band", type=int, default=1)
    args = parser.parse_args()
    scene = build(**vars(args))
    target = args.snapshot.with_suffix(".terrain.json")
    target.write_text(json.dumps(scene, separators=(",", ":"), allow_nan=False))
    print(f"{target}: {MESH+1}² vertices, {COVER}² cover samples, elevation RMSE {scene['rmse']} m")


if __name__ == "__main__":
    main()
