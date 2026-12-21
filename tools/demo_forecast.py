"""A one-file offline page of forecasts from the research candidate on development fires, good and bad alike.

    PYTHONPATH=. datasets/raw/.venv/bin/python tools/demo_forecast.py     writes docs/tracks/demo/forecast_demo.html

Which cases are shown is fixed by rank in the saved scores, not chosen by eye: growth cases at the 10th, 50th and 90th
percentile of IoU, at horizons 3 and 6 h, and the quiet cases with the median and 90th percentile false alarm. Each forecast
comes from a model that did not train on that fire, or on any fire near it in date or place.
"""
import base64
import json
import struct
import tempfile
import time
import zlib
from pathlib import Path

import numpy as np

from fireline.ingest import Log, Record
from tools import benchmark as B
from tools import forecaster as F
from tools import progression as P

OUT = P.ROOT / "docs" / "tracks" / "demo"
E3 = P.ROOT / "docs" / "tracks" / "evidence" / "P3"


def png(rgb):
    h, w = rgb.shape[:2]
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    lines = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(lines, 9)) + chunk(b"IEND", b"")


def picture(fire, known, cells, p, later):
    """Burned at issue dark, forecast chance yellow to red, the outline of what actually burned in the window blue."""
    shown = np.zeros(cells.shape, bool)
    shown[cells] = p > 0.02
    rows, cols = np.nonzero(shown | later | known["burned"])
    top, bottom = max(rows.min() - 8, 0), rows.max() + 9
    left, right = max(cols.min() - 8, 0), cols.max() + 9
    img = np.where(fire["fuel"][..., None] > 0, (232, 236, 226), (205, 214, 224)).astype(float)
    chance = np.zeros(cells.shape)
    chance[cells] = p
    strength = np.clip(chance / 0.5, 0, 1)[..., None]
    colour = np.dstack([np.full(cells.shape, 225), 220 * (1 - np.clip(chance / 0.6, 0, 1)), np.full(cells.shape, 30)])
    img = img * (1 - strength) + colour * strength
    img[known["burned"]] = (50, 45, 45)
    new = later & ~known["burned"]
    inner = new.copy()
    inner[1:] &= new[:-1]
    inner[:-1] &= new[1:]
    inner[:, 1:] &= new[:, :-1]
    inner[:, :-1] &= new[:, 1:]
    img[new & ~inner] = (20, 60, 200)
    cut = img[top:bottom, left:right].astype(np.uint8)
    scale = max(1, 420 // max(cut.shape[:2]))
    return png(np.repeat(np.repeat(cut, scale, axis=0), scale, axis=1))


def table(rows):
    head = "<tr><th>Step</th><th>Tier</th><th>Burned</th><th>Expected new, 3 h</th><th>80% range</th><th>Why</th></tr>"
    return "<table>" + head + "".join("<tr>" + "".join(f"<td>{v}</td>" for v in r) + "</tr>" for r in rows) + "</table>"


def updates(name="Mogadouro_20072021"):
    """The saved forecaster on one fire: its real records as they arrive, then made-up faults. Behaviour, not accuracy."""
    engine, fire = F.load(), P.load(name)
    if engine is None:
        return "<p>No evaluated model file: the forecaster abstains. Run tools/forecaster.py evaluate.</p>"

    def step(label, records, issue):
        with tempfile.TemporaryDirectory() as d:
            log = Log(Path(d) / "log.jsonl")
            for r in records:
                log.add(r)
            out, _, _ = engine.forecast(fire, log, issue, 3)
        low_high = "&ndash;".join(f"{v:g}" for v in out.get("new_ha_80", [])) + (" (not reliable)" if "uncertainty" in out else "")
        return [label, f"<b>{out['tier']}</b>", out.get("burned_ha", ""), out.get("expected_new_ha", ""),
                low_high if "new_ha_80" in out else "", "; ".join(out["reasons"])]

    real, records = [], []
    for i, t in enumerate(fire["times"][:6]):
        records += [F.perimeter_record(fire, i), F.weather_record(fire, t)]
        real.append(step(f"map {i + 1} arrives, {F.when(fire, t)[11:16]}", records, F.when(fire, t)))
    i = min(2, len(fire["times"]) - 1)
    t = fire["times"][i]
    maps = [F.perimeter_record(fire, k) for k in range(i + 1)]
    good = F.weather_record(fire, t)
    now = F.when(fire, t)
    shrunk = Record("perimeter", "simulated bad source", now, now, 100.0, "measured", {"cells": maps[-1].values["cells"][:5]})
    storm = Record("weather", "simulated extreme", now, now, 25000.0, "analysed", {**good.values, "wind_speed_ms": 40.0})
    faults = [step("all inputs present", [*maps, good], now), step("weather feed lost", maps, now),
              step("weather 6 h old", [*maps, F.weather_record(fire, t - 360)], now),
              step("wind far outside training range", [*maps, storm], now), step("a source reports a smaller fire", [*maps, shrunk, good], now),
              step("no perimeter at all", [good], now)]
    return (f"<p>{name.replace('_', ' ')}. The saved model was fitted on all development fires, this one included, so these rows "
            "show how it behaves, not how accurate it is.</p><h3>Records arriving in order</h3>" + table(real) +
            "<h3>Faults (made up, to exercise the fallback)</h3>" + table(faults))


def choose(rows, keys):
    """(label, case key) by the fixed ranks."""
    at = {k: n for n, k in enumerate(rows["columns"])}
    scores = rows["models"]["V0"]
    grew = sorted((v[at["iou"]], k) for k, v in scores.items() if v[at["new_ha"]] and k.split("__")[2] in ("3", "6") and k in keys)
    quiet = sorted((v[at["expected_ha"]], k) for k, v in scores.items() if not v[at["new_ha"]] and k in keys)
    pick = lambda ranked, q: ranked[int(q * (len(ranked) - 1))][1]
    return [("Growth case, weak (10th percentile)", pick(grew, .1)), ("Growth case, typical (median)", pick(grew, .5)),
            ("Growth case, strong (90th percentile)", pick(grew, .9)), ("Maps show no growth (unverified): typical false alarm", pick(quiet, .5)),
            ("Maps show no growth (unverified): bad false alarm (90th percentile)", pick(quiet, .9))]


def main():
    result = json.loads((E3 / "results_F.json").read_text())
    name = result["adopted"]
    setting = max((c["setting"] for c in result["choices_by_fold"][name]), key=[c["setting"] for c in result["choices_by_fold"][name]].count)
    bench = B.Bench("F")
    rows = json.loads((E3 / "rows_F.json").read_text())
    cards = []
    for label, key in choose(rows, {r["key"] for r in bench.rows}):
        j = next(k for k, r in enumerate(bench.rows) if r["key"] == key)
        fire_name, i, h = key.split("__")
        test = {n for n in bench.fires if bench.fold[n] == bench.fold[fire_name]}
        pool = B.purge(bench.where, test, bench.fires, B.BUFFER_KM)
        model = bench.fit("trees", setting, pool)
        fire = P.load(fire_name)
        start = time.perf_counter()
        known = P.state(fire, int(i))
        cells, far, near = P.candidates(fire, known, float(h))
        wx = P.weather(fire, known["t"])
        p = model(P.features(fire, float(h), cells, far, near, known, wx))
        took = time.perf_counter() - start
        later = np.nan_to_num(fire["arrival"], nan=np.inf) <= known["t"] + 60 * float(h)
        wind = float(np.hypot(wx["u"], wx["v"]))
        towards = float(np.degrees(np.arctan2(wx["u"], wx["v"])) % 360)
        cards.append(f"""<section><h2>{label}</h2><p>{fire_name.replace('_', ' ')}: forecast {float(h):g} h ahead.
Burned at issue {int(known['burned'].sum())} ha. Wind {wind:.1f} m/s blowing towards {towards:.0f}&deg;.</p>
<img alt="map" src="data:image/png;base64,{base64.b64encode(picture(fire, known, cells, p, later)).decode()}">
<p>Expected new area <b>{p[~np.isnan(fire['arrival'][cells])].sum():.0f} ha</b>, mapped new area <b>{int((later & ~known['burned']).sum())} ha</b>.
Computed in {took:.2f} s.</p></section>""")
        print(label, key, flush=True)
    f, g = result["all"][name], json.loads((E3 / "results_G.json").read_text())["all"][name]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "forecast_demo.html").write_text(f"""<!doctype html><meta charset="utf-8"><title>Fireline research forecasts</title>
<style>body{{font:15px/1.45 system-ui,sans-serif;max-width:980px;margin:24px auto;padding:0 16px;color:#222}}
section{{display:inline-block;vertical-align:top;width:460px;margin:0 14px 18px 0}}img{{image-rendering:pixelated;max-width:100%}}
h2{{font-size:16px}}table{{border-collapse:collapse;font-size:13px}}td,th{{border:1px solid #ccc;padding:4px 8px;text-align:left}}.warn{{border:2px solid #b00;padding:10px 14px}}</style>
<h1>Fire growth forecasts: research prototype</h1>
<p class="warn"><b>Not for firefighting, evacuation or any life-safety use.</b> Portuguese fires replayed from maps made
afterwards, with reanalysis weather. Never tested on Indian fires. It often predicts spread for fires that have stopped.
This model was chosen as the fallback: no candidate, this one included, has passed its qualification rules.</p>
<p>Model: boosted trees ({name}). Development results, fixed horizons: overlap (IoU) {f['iou']:.3f}, probability skill
{f['brier_skill']:.3f}. A separate test, growth intervals only up to the next map (24 h at most): {g['iou']:.3f} and {g['brier_skill']:.3f}. Low numbers: most of each forecast is uncertain.</p>
<p><b>Dark</b>: burned when the forecast was made. <b>Yellow to red</b>: chance of burning (red 50% or more).
<b>Blue outline</b>: what the maps show had burned by the end of the window. Examples are picked by score rank.</p>
{''.join(cards)}
<h2>Updates, fallback and abstention</h2>{updates()}""")
    print(OUT / "forecast_demo.html")


if __name__ == "__main__":
    main()
