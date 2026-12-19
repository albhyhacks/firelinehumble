"""Just enough geography to place outside data on the grid without a GIS library."""
import struct
import zlib
from pathlib import Path

import numpy as np

KINDS = {(1, 8): "u1", (1, 16): "u2", (1, 32): "u4", (2, 8): "i1", (2, 16): "i2", (2, 32): "i4",
         (3, 32): "f4", (3, 64): "f8"}
SIZES = {1: "B", 2: "s", 3: "H", 4: "I", 5: "II", 6: "b", 8: "h", 9: "i", 11: "f", 12: "d"}
MAX_PIXELS = 5_000_000


def to_utm(lon, lat, zone):
    """WGS 84 degrees to UTM metres, northern hemisphere, good to well under a metre."""
    a, f, k0 = 6378137.0, 1 / 298.257223563, 0.9996
    e2 = f * (2 - f)
    ep2 = e2 / (1 - e2)
    lat, dlon = np.radians(lat), np.radians(np.asarray(lon) - (zone * 6 - 183))
    n = a / np.sqrt(1 - e2 * np.sin(lat) ** 2)
    t, c, b = np.tan(lat) ** 2, ep2 * np.cos(lat) ** 2, dlon * np.cos(lat)
    m = a * ((1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256) * lat
             - (3 * e2 / 8 + 3 * e2**2 / 32 + 45 * e2**3 / 1024) * np.sin(2 * lat)
             + (15 * e2**2 / 256 + 45 * e2**3 / 1024) * np.sin(4 * lat) - 35 * e2**3 / 3072 * np.sin(6 * lat))
    x = k0 * n * (b + (1 - t + c) * b**3 / 6 + (5 - 18 * t + t**2 + 72 * c - 58 * ep2) * b**5 / 120) + 500_000
    y = k0 * (m + n * np.tan(lat) * (b**2 / 2 + (5 - t + 9 * c + 4 * c**2) * b**4 / 24
                                     + (61 - 58 * t + t**2 + 600 * c - 330 * ep2) * b**6 / 720))
    return x, y


def _lzw(data):
    out, table, width, buffer, bits, last = bytearray(), [], 9, 0, 0, None
    for byte in data:
        buffer, bits = (buffer << 8) | byte, bits + 8
        while bits >= width:
            bits -= width
            code = buffer >> bits
            buffer &= (1 << bits) - 1
            if code == 256:
                table, width, last = [bytes([i]) for i in range(256)] + [b"", b""], 9, None
                continue
            if code == 257:
                return bytes(out)
            if last is None:
                entry = table[code]
            else:
                entry = table[code] if code < len(table) else last + last[:1]
                table.append(last + entry[:1])
            out += entry
            last = entry
            width = 9 if len(table) < 511 else 10 if len(table) < 1023 else 11 if len(table) < 2047 else 12
    return bytes(out)


def read_geotiff(path, band=1):
    """(values with nodata as nan, x of column edges start, y of row edges start, pixel width, height, EPSG)."""
    raw = Path(path).read_bytes()
    if raw[:2] not in (b"II", b"MM"):
        raise ValueError("this is not a TIFF file")
    e = "<" if raw[:2] == b"II" else ">"
    magic, at = struct.unpack(e + "HI", raw[2:8])
    if magic != 42:
        raise ValueError("BigTIFF is not supported, convert it to a normal GeoTIFF")
    tags = {}
    for k in range(struct.unpack_from(e + "H", raw, at)[0]):
        tag, kind, count = struct.unpack_from(e + "HHI", raw, at + 2 + 12 * k)
        if kind not in SIZES:
            continue
        code = f"{count}s" if kind == 2 else SIZES[kind] * count
        where = at + 10 + 12 * k
        if struct.calcsize(e + code) > 4:
            where = struct.unpack_from(e + "I", raw, where)[0]
        tags[tag] = struct.unpack_from(e + code, raw, where)
    wide, high = tags[256][0], tags[257][0]
    if wide * high > MAX_PIXELS:
        raise ValueError(f"the image is {wide} x {high} pixels, crop it to the map area first")
    bands, squeeze, predictor = tags.get(277, (1,))[0], tags.get(259, (1,))[0], tags.get(317, (1,))[0]
    kind = KINDS.get((tags.get(339, (1,))[0], tags.get(258, (1,))[0]))
    if kind is None or squeeze not in (1, 5, 8, 32946) or predictor not in (1, 2, 3) or not 1 <= band <= bands:
        raise ValueError("this kind of GeoTIFF is not supported, save it uncompressed or with DEFLATE and no predictor")
    split = tags.get(284, (1,))[0] == 2  # bands stored one after another
    inside = 1 if split else bands
    tiled = 322 in tags
    w, h = (tags[322][0], tags[323][0]) if tiled else (wide, min(tags.get(278, (high,))[0], high))
    starts, lengths = (tags[324], tags[325]) if tiled else (tags[273], tags[279])
    across, down = -(-wide // w), -(-high // h)
    out = np.empty((high, wide))
    for k in range(across * down):
        j = k + (band - 1) * across * down if split else k
        block = raw[starts[j]:starts[j] + lengths[j]]
        block = _lzw(block) if squeeze == 5 else zlib.decompress(block) if squeeze != 1 else block
        r, c = k // across * h, k % across * w
        rows = h if tiled else min(h, high - r)
        if predictor == 3:  # decimals: high bytes of a line first, then differences
            deep = np.dtype(kind).itemsize
            split_up = np.frombuffer(block, "u1", rows * w * inside * deep).reshape(rows, w * deep, inside)
            split_up = np.cumsum(split_up, axis=1, dtype="u1").reshape(rows, deep, w * inside)
            part = np.ascontiguousarray(split_up.transpose(0, 2, 1)).view(">" + kind).reshape(rows, w, inside)
        else:
            part = np.frombuffer(block, e + kind, rows * w * inside).reshape(rows, w, inside)
        if predictor == 2:
            part = np.cumsum(part, axis=1, dtype=part.dtype)
        part = part[:, :, 0 if split else band - 1]
        out[r:r + h, c:c + w] = part[:high - r, :wide - c]
    if 42113 in tags:
        text = tags[42113][0].split(b"\0")[0].strip()
        out[out == float(text)] = np.nan
    if 33550 not in tags or 33922 not in tags:
        return out, None, None, None, None, None
    (sx, sy, *_), (i, j, _, x, y, _) = tags[33550], tags[33922][:6]
    keys = tags.get(34735, ())
    codes = {keys[k]: keys[k + 3] for k in range(4, len(keys) - 3, 4) if keys[k + 1] == 0}
    return out, x - i * sx, y + j * sy, sx, sy, codes.get(3072, codes.get(2048))
