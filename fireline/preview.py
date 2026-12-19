"""Draw one fire: fuel map on the left, ignition time on the right.

python -m fireline.preview --seed 1
"""
import argparse
import struct
import zlib
from pathlib import Path

import numpy as np

from .engine import simulate
from .snapshot import N, wind_by_step
from .synthetic import make_map

SCALE = 10
FUEL_RGB = np.array([[70, 120, 190], [214, 203, 120], [170, 175, 90],
                     [125, 145, 75], [75, 125, 80], [35, 85, 60]], float)
EARLY, LATE = np.array([255, 245, 160.0]), np.array([150, 10, 30.0])


def write_png(path, rgb):
    h, w, _ = rgb.shape
    rows = np.hstack([np.zeros((h, 1), np.uint8), rgb.astype(np.uint8).reshape(h, -1)]).tobytes()

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def draw(snap, lit, t_end):
    dy, dx = np.gradient(snap.elevation, 100.0)
    shade = np.clip(1 + 0.8 * (dx + dy), 0.55, 1.3)[..., None]  # light from the north-west
    land = np.clip(FUEL_RGB[np.where(snap.burnable, snap.fuel, 0)] * shade, 0, 255)
    fire = land * 0.45
    burned = np.isfinite(lit)
    fire[burned] = EARLY + (LATE - EARLY) * (lit[burned] / t_end)[:, None]
    for r, c in snap.ignition:
        fire[r, c] = land[r, c] = (255, 0, 255)
    return np.hstack([land, np.full((N, 1, 3), 255.0), fire]).repeat(SCALE, 0).repeat(SCALE, 1)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1, help="map and fire seed (0-99 for development)")
    ap.add_argument("--minutes", type=int, default=720)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    out = Path(a.out or f"runs/preview_seed{a.seed}.png")
    snap = make_map(a.seed)
    lit = simulate(snap, wind_by_step(snap, a.minutes), np.full((N, N), np.inf), a.seed, a.minutes)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_png(out, draw(snap, lit, a.minutes))
    print(f"{out}: synthetic map {a.seed}, {np.isfinite(lit).sum()} ha burned in {a.minutes} min, no crews. "
          "Magenta = start, yellow = early, dark red = late, blue = cannot burn.")


if __name__ == "__main__":
    main()
