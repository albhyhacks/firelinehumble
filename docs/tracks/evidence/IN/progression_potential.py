"""Could the satellite detections around the Nilgiris give timestamped fire progressions?
PYTHONPATH=. python docs/tracks/evidence/IN/progression_potential.py"""
import csv
from collections import Counter
from datetime import datetime

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

rows = list(csv.DictReader(open("data/nilgiris/detections.csv")))
print("columns:", list(rows[0]))
lat = np.array([float(r["latitude"]) for r in rows])
lon = np.array([float(r["longitude"]) for r in rows])
when = [f"{r['acq_date']} {int(r['acq_time']):04d}" if "acq_time" in r else r["acq_date"] for r in rows]
hours = np.array([(datetime.strptime(w, "%Y-%m-%d %H%M" if " " in w else "%Y-%m-%d") - datetime(2012, 1, 1)).total_seconds() / 3600
                  for w in when])
x, y = lon * 111.32 * np.cos(np.radians(11.5)), lat * 110.57
close = (np.hypot(x[:, None] - x[None], y[:, None] - y[None]) <= 1.0) & (np.abs(hours[:, None] - hours[None]) <= 48)
_, event = connected_components(csr_matrix(close), directed=False)
passes = Counter()
for e in np.unique(event):
    passes[len(set(hours[event == e]))] += 1
total = sum(passes.values())
many = [e for e in np.unique(event) if len(set(hours[event == e])) >= 3]
print(f"{len(rows)} detections, {total} events (within 1 km and 2 days)")
for k in (1, 2, 3, 5):
    n = sum(v for p, v in passes.items() if p >= k)
    print(f"  seen at {k} or more overpass times: {n} ({n / total:.0%})")
if many:
    pixels = [int((event == e).sum()) for e in many]
    print("  detections in events seen 3+ times: median", int(np.median(pixels)), "max", max(pixels))
