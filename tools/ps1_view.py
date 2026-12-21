"""One offline page of the organiser checkpoints: the estimated fire and the 60-minute forecasts. Inputs only, no truth.

    PYTHONPATH=. python tools/ps1_view.py      after tools/ps1.py; writes datasets/processed/ps1v3/view.html
"""
import base64
import json
import struct
import zlib

import numpy as np
import pandas as pd

from tools import ps1

SHOWN = {"distance": "distance only (primary)", "trees_lite": "V0-lite (experimental, failed its gate)"}


def png(rgb):
    h, w = rgb.shape[:2]
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    lines = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(lines, 9)) + chunk(b"IEND", b"")


def picture(rows):
    """Grey: estimated affected. Black: estimated burning. Yellow to red: chance newly affected in 60 minutes. North up."""
    grid = lambda c: np.flipud(rows[c].to_numpy().reshape(ps1.N, ps1.N))
    new = np.clip(grid("new_affected_6") / 0.3, 0, 1)[..., None]
    img = np.where(grid("burnable")[..., None] > 0, (232, 236, 226), (150, 160, 170)).astype(float)
    colour = np.dstack([np.full(new.shape[:2], 225), 220 * (1 - new[..., 0]), np.full(new.shape[:2], 30)])
    img = img * (1 - new) + colour * new
    img[grid("affected_now") >= 0.5] = (125, 115, 110)
    img[grid("burning_now") >= 0.5] = (20, 15, 15)
    return base64.b64encode(png(np.repeat(np.repeat(img.astype(np.uint8), 4, axis=0), 4, axis=1))).decode()


def main():
    states = {(s["scenario_id"], s["cutoff_step"]): s for s in json.loads((ps1.OUT / "manifest.json").read_text())["states"]}
    made = {n: pd.read_csv(ps1.MADE / f"predictions_{n}.csv") for n in SHOWN}
    body = []
    for (scenario, k), state in states.items():
        pictures = "".join(f"<figure><img alt='map' src='data:image/png;base64,{picture(p[(p.scenario_id == scenario) & (p.cutoff_step == k)])}'>"
                           f"<figcaption>{SHOWN[n]}: {state[f'new60_{n}']} new cells expected</figcaption></figure>" for n, p in made.items())
        u, v = state["wind_to_east_north_ms"]
        body.append(f"<h2>{scenario}, minute {10 * k}</h2><p>About {state['expected_affected']} cells affected, {state['expected_burning']} burning. "
                    f"Wind {np.hypot(u, v):.1f} m/s towards {np.degrees(np.arctan2(u, v)) % 360:.0f}&deg;. {state['cells_never_seen']} cells never seen "
                    f"by any sensor.</p>{pictures}")
    (ps1.MADE / "view.html").write_text("<!doctype html><meta charset='utf-8'><title>Organiser checkpoints</title><style>body{font:14px system-ui;"
        "max-width:900px;margin:20px auto}figure{display:inline-block;margin:0 14px 10px 0}img{width:380px;image-rendering:pixelated}</style>"
        "<h1>Organiser checkpoints: estimated state and 60-minute forecasts</h1><p><b>Unscored. Not validated on this data. Not for any "
        "operational use.</b> Black: estimated burning. Grey: estimated affected. Yellow to red: chance newly affected (red 30% or more). "
        "North up.</p>" + "".join(body))
    print(ps1.MADE / "view.html")


if __name__ == "__main__":
    main()
