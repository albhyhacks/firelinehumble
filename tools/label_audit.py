"""Check benchmark F's labels against satellite hotspots, which the fire maps were not scored from here.

    datasets/raw/.venv/bin/python tools/label_audit.py fetch    Portugal VIIRS, 2015-2024, open country files (online)
    PYTHONPATH=. datasets/raw/.venv/bin/python tools/label_audit.py    writes docs/tracks/evidence/P4/label_audit.json

A hotspot more than 500 m outside what had burned by t, and within 5 km of it, between t and t+h says the fire was
somewhere new: it contradicts "no growth". Two are asked for, against stray pixels. No hotspot proves nothing: satellites
pass a few times a day and clouds and smoke hide fire. Development fires only.
"""
import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import numpy as np
from scipy.ndimage import distance_transform_edt

from tools import progression as P

RAW = P.ROOT / "datasets" / "raw" / "viirs"
OUT = P.ROOT / "docs" / "tracks" / "evidence" / "P4"
SATELLITES = {"viirs-snpp": range(2015, 2025), "viirs-jpss1": range(2018, 2025)}
OUTSIDE_M, WITHIN_M, NEEDED = 500, 5000, 2


def fetch():
    RAW.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for sat, years in SATELLITES.items():
        for y in years:
            url = f"https://firms.modaps.eosdis.nasa.gov/data/country/{sat}/{y}/{sat}_{y}_Portugal.csv"
            path = RAW / f"{sat}_{y}.csv"
            if not path.exists():
                try:
                    with urlopen(Request(url, headers={"User-Agent": "research-client"}), timeout=180) as reply:
                        data, want = reply.read(), int(reply.headers.get("Content-Length") or 0)
                except OSError as e:
                    print(sat, y, "not available:", e, flush=True)
                    continue
                assert not want or want == len(data), f"short file {url}"
                assert data.startswith(b"latitude,longitude"), f"not the expected table: {url}"
                path.write_bytes(data)
            manifest[path.name] = {"url": url, "bytes": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            print(path.name, path.stat().st_size, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "viirs_manifest.json").write_text(json.dumps(manifest, indent=1))


def hotspots():
    """x, y (EPSG:32629, m) and UTC minutes since 2015 of every detection that is not low confidence."""
    from pyproj import Transformer
    lat, lon, when = [], [], []
    for path in sorted(RAW.glob("viirs-*.csv")):
        with open(path) as f:
            for r in csv.DictReader(f):
                if r["confidence"] != "l" and r["type"] == "0":       # presumed vegetation fire
                    lat.append(float(r["latitude"])), lon.append(float(r["longitude"]))
                    stamp = datetime.strptime(f"{r['acq_date']} {int(r['acq_time']):04d}", "%Y-%m-%d %H%M")
                    when.append((stamp - datetime(2015, 1, 1)).total_seconds() / 60)
    x, y = Transformer.from_crs(4326, 32629, always_xy=True).transform(np.array(lon), np.array(lat))
    return x, y, np.array(when)


def utc_minutes(local_text):
    """Minutes since 2015 (UTC) of a PT-FireSprd local time."""
    local = datetime.fromisoformat(local_text).replace(tzinfo=ZoneInfo("Europe/Lisbon"))
    return (local.astimezone(timezone.utc) - datetime(2015, 1, 1, tzinfo=timezone.utc)) / timedelta(minutes=1)


def main():
    x, y, when = hotspots()
    order = np.argsort(when)
    x, y, when = x[order], y[order], when[order]
    cases = []
    for name in P.names():
        fire = P.load(name)
        rows, cols = fire["arrival"].shape
        col, row = np.floor((x - fire["x0"]) / 100).astype(int), np.floor((fire["y1"] - y) / 100).astype(int)
        on_map = (col >= 0) & (col < cols) & (row >= 0) & (row < rows)
        t0 = utc_minutes(fire["t0"])
        far_from = {}
        for i, h in P.forecast_cases(fire):
            known = P.state(fire, i)
            if not known["burned"].any():
                continue
            cells = P.candidates(fire, known, h)[0]
            judged, grew, missed = P.outcome(fire, known["t"] + 60 * h, cells, known["burned"])
            if not judged.any():
                continue
            if i not in far_from:
                far_from[i] = distance_transform_edt(~known["burned"]) * 100
            start = t0 + known["t"]
            window = slice(*np.searchsorted(when, [start + 1, start + 60 * h + 1]))
            here = on_map[window]
            d = far_from[i][row[window][here], col[window][here]]
            new = int(((d > OUTSIDE_M) & (d <= WITHIN_M)).sum())
            old = int((d <= OUTSIDE_M).sum())
            passes = window.stop > window.start          # someone's hotspot in Portugal: a satellite came by
            seen = "new ground" if new >= NEEDED else "only old ground" if old or new else "nothing near" if passes else "no pass"
            record = "past last map" if known["t"] + 60 * h > fire["times"][-1] else "inside record"
            cases.append({"key": f"{name}__{i}__{h:g}", "fire": name, "h": h, "grew": bool(grew.sum() + missed), "record": record,
                          "satellite": seen, "hotspots_new": new, "hotspots_old": old})
    table = Counter((c["grew"], c["record"], c["satellite"]) for c in cases)
    summary = [{"grew": g, "record": r, "satellite": s, "cases": n} for (g, r, s), n in sorted(table.items())]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "label_audit.json").write_text(json.dumps({"detections": len(when), "rule": [OUTSIDE_M, WITHIN_M, NEEDED],
                                                      "summary": summary, "cases": cases}, indent=1))
    for row_ in summary:
        print(row_)


if __name__ == "__main__":
    fetch() if "fetch" in sys.argv else main()
