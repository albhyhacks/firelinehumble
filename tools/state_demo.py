"""Offline demonstration of the experimental state estimator and front velocity. Scores nothing on organiser data.

    PYTHONPATH=. python tools/state_demo.py      writes datasets/processed/state/demo.html, and predictions.csv if the
                                                 organiser package is present
"""
import base64
import json
import struct
import time
import zipfile
import zlib
from pathlib import Path

import numpy as np
import pandas as pd

from tools import fire_state, ps1
from tools import synthetic_fires as S
from tools.state_eval import CUTS, OUT

MADE = Path(__file__).parent.parent / "datasets" / "processed" / "state"


def picture(grids):
    """[(burning, affected), ...] side by side, north up, as an inline image: red burning, orange affected."""
    tiles = []
    for burning, affected in grids:
        b, a = np.asarray(burning, float), np.asarray(affected, float)
        rgb = np.stack([255 - 55 * a, 255 - 230 * np.maximum(0.55 * a, b), 255 - 225 * a], 2).astype(np.uint8)
        tiles.append(np.pad(np.kron(rgb[::-1], np.ones((3, 3, 1), np.uint8)), ((3, 3), (3, 3), (0, 0))))
    image = np.hstack(tiles).astype(np.uint8)
    chunk = lambda name, data: struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", image.shape[1], image.shape[0], 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + row.tobytes() for row in image))) + chunk(b"IEND", b""))
    return f'<img src="data:image/png;base64,{base64.b64encode(png).decode()}">'


def both(readings, scenario, k, ignition, burnable):
    old = ps1.front(readings, scenario, k, ignition, burnable)[:2]
    made = fire_state.estimate(readings, scenario, k, ignition, burnable)
    return old, made


def main():
    test = json.loads((OUT / "test.json").read_text())
    page = ["<!doctype html><meta charset=utf-8><title>Fireline: experimental fire state</title>",
            "<style>body{font:15px sans-serif;max-width:1000px;margin:20px auto}img{max-width:100%;border:1px solid #888}</style>",
            "<h1>Experimental fire-state estimate (v4)</h1><p><b>Simulated results are not real-world accuracy.</b> Columns are "
            f"steps {', '.join(map(str, CUTS))}. Red: burning. Orange: affected.</p>",
            f"<p>On 40 simulated fires, v4 against the current estimate: burning IoU {test['v4']['burning']['iou']} vs "
            f"{test['v3']['burning']['iou']}, affected IoU {test['v4']['affected']['iou']} vs {test['v3']['affected']['iou']}.</p>"]
    fire = S.make(1000)
    rows = {"Simulated truth": [], "Current (v3)": [], "Experimental (v4)": []}
    for k in CUTS:
        old, made = both(fire["readings"], "S", k, fire["ignition"], fire["burnable"])
        rows["Simulated truth"].append(S.truth(fire, k)[:2])
        rows["Current (v3)"].append(old)
        rows["Experimental (v4)"].append((made["burning"], made["affected"]))
    page.append("<h2>Simulated fire 1000 (the first test seed, not chosen)</h2>")
    page += [f"<h3>{name}</h3>{picture(grids)}" for name, grids in rows.items()]
    if ps1.PACKAGE.exists():
        with zipfile.ZipFile(ps1.PACKAGE) as z:
            land, t = ps1.terrain(z), ps1.thermal(z)
            cuts = pd.read_csv(z.open("checkpoints.csv"))
            catalog = pd.read_csv(z.open("scenario_catalog.csv")).set_index("scenario_id")
        tables, slowest = [], 0.0
        page.append("<h2>Organiser inputs: estimates only, no truth shown, nothing scored</h2>")
        for scenario, group in cuts.groupby("scenario_id", sort=False):
            ignition = int(catalog.loc[scenario, "initial_ignition_cell"][1:])
            rows = {"Current (v3)": [], "Experimental (v4)": []}
            for k in group["cutoff_step"]:
                start = time.time()
                old, made = both(t, scenario, k, ignition, land["burnable"])
                slowest = max(slowest, time.time() - start)
                new30, new60 = fire_state.carry(made)
                tables.append(ps1.table(scenario, k, made["burning"], made["affected"], new30, new60, land["burnable"]))
                rows["Current (v3)"].append(old)
                rows["Experimental (v4)"].append((made["burning"], made["affected"]))
            page.append(f"<h3>{scenario}</h3>" + "".join(f"<p>{name}<br>{picture(grids)}</p>" for name, grids in rows.items()))
    MADE.mkdir(parents=True, exist_ok=True)
    (MADE / "demo.html").write_text("\n".join(page))
    if ps1.PACKAGE.exists():
        pd.concat(tables).to_csv(MADE / "predictions.csv", index=False)
        print(f"{sum(map(len, tables))} experimental rows, slowest checkpoint {slowest:.2f} s")
    print(MADE / "demo.html")


if __name__ == "__main__":
    main()
