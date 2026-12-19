"""Make five messy data packages with problems picked at random, for a blind test of the importer.

python tools/make_messy.py OUT_DIR ANSWER_DIR     prints nothing about what it picked

Each package is what an outsider might send: data files and a short notes.txt. The answers go to another folder,
to be opened only after the settings files are written.
"""
import json
import secrets
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
from fireline.synthetic import make_map

NAMES = {"row": ["r", "y_idx", "zeile", "line_no"], "col": ["c", "x_idx", "spalte", "sample_no"],
         "elevation": ["alt", "dem", "z", "height_asl"], "fuel": ["veg", "cover_type", "lulc", "class"],
         "density": ["canopy", "cov", "ndens"], "moisture": ["fmc", "moist", "dfm"],
         "time": ["t", "timestamp", "obs_time"], "speed": ["ws", "wind_spd", "ff"], "direction": ["wd", "wdir", "dd"]}
FUEL = [{0: "Water body", 1: "Grassland", 2: "Scrub", 3: "Deciduous forest", 4: "Eucalyptus/pine", 5: "Shola"},
        {0: "W", 1: "G", 2: "SH", 3: "DF", 4: "PL", 5: "EV"}, {0: 80, 1: 30, 2: 20, 3: 11, 4: 12, 5: 13}]
MEANS = {0: "water", 1: "grass", 2: "shrub", 3: "dry forest", 4: "plantation", 5: "shola (evergreen)"}


def package(rng, out, answer):
    out.mkdir(parents=True)
    answer.mkdir(parents=True)
    pick = lambda options: options[rng.integers(len(options))]
    m, notes = make_map(int(rng.integers(100, 900))), ["Data package"]
    fuel = np.where(m.blocked, 0, m.fuel)
    name = {k: pick(v) for k, v in NAMES.items()}
    first, south = int(rng.integers(0, 2)), bool(rng.integers(0, 2))
    book = pick(FUEL)
    notes.append(f"Cells are 100 m, counted from {first}; the first row is the {'south' if south else 'north'} edge.")
    notes.append("Vegetation codes: " + ", ".join(f"{v} = {MEANS[k]}" for k, v in book.items()))

    foot, percent = bool(rng.integers(0, 2)), [bool(x) for x in rng.integers(0, 2, 2)]
    z = m.elevation / (0.3048 if foot else 1)
    d, w = m.density * (100 if percent[0] else 1), m.moisture * (100 if percent[1] else 1)
    notes.append(f"Heights in {'feet' if foot else 'metres'}, vegetation cover as {'percent' if percent[0] else 'fraction'}, "
                 f"fuel moisture as {'percent' if percent[1] else 'fraction'}.")
    touched = np.zeros((64, 64), bool)
    table = []
    for r in range(64):
        for c in range(64):
            v = [f"{z[r, c]:.2f}", str(book[int(fuel[r, c])]), f"{d[r, c]:.4f}", f"{w[r, c]:.4f}"]
            if rng.random() < 0.02:
                v[rng.integers(4)] = pick(["", "NA", "-9999", "?", "null"])
                touched[r, c] = True
            table.append([str((63 - r if south else r) + first), str(c + first), *v])
    table += [table[k] for k in rng.integers(0, 4096, rng.integers(0, 40))]
    for k in rng.integers(0, 4096, rng.integers(0, 4)):  # spikes
        table[k] = [*table[k][:2], "99999", *table[k][3:]]
        touched[k // 64, k % 64] = True
    if rng.integers(0, 2):
        rng.shuffle(table)
    head = [name[k] for k in ("row", "col", "elevation", "fuel", "density", "moisture")]
    kind = pick(["csv", "semicolon", "title", "utf16", "json", "two files"])
    if kind in ("csv", "two files"):
        cut = 4 if kind == "two files" else 6
        (out / "terrain.csv").write_text("\n".join(",".join(x[:cut]) for x in [head, *table]))
        if cut == 4:
            (out / "state.csv").write_text("\n".join(",".join(x[:2] + x[4:]) for x in [head, *table]))
    elif kind == "semicolon":
        (out / "terrain.csv").write_text("\n".join([";".join(head)] + [";".join(x).replace(".", ",") for x in table]))
    elif kind == "title":
        (out / "terrain.csv").write_text("Forest survey export\nDraft, do not circulate\n" + "\n".join(",".join(x) for x in [head, *table]))
    elif kind == "utf16":
        (out / "terrain.txt").write_text("\n".join("\t".join(x) for x in [head, *table]), encoding="utf-16")
    else:
        (out / "terrain.json").write_text(json.dumps({"meta": {"v": 1}, "grid": {"cells": [dict(zip(head, x)) for x in table]}}))

    # Wind: hourly readings, with the start time given in the notes.
    unit, factor = pick([("m/s", 1), ("km/h", 3.6), ("knots", 1 / 0.514444), ("mph", 1 / 0.44704)])
    to, stamp = bool(rng.integers(0, 2)), pick(["%Y-%m-%dT%H:%M:%SZ", "%d/%m/%Y %H:%M", "%d %b %Y %H:%M"])
    day = np.datetime64("2024-03-05T06:00") + np.timedelta64(int(rng.integers(0, 20)), "D")
    rows = []
    for t, (u, v) in zip(m.wind_time, m.wind_uv):
        a = np.degrees(np.arctan2(u, v) if to else np.arctan2(-u, -v)) % 360
        when = (day + np.timedelta64(int(t), "m")).astype("datetime64[s]").item()
        rows.append({name["time"]: when.strftime(stamp), name["speed"]: f"{np.hypot(u, v) * factor:.3f}", name["direction"]: f"{a:.1f}"})
    if rng.integers(0, 2):
        rows.insert(3, rows[2])
    if rng.integers(0, 2):
        rng.shuffle(rows)
    if rng.integers(0, 2):
        (out / "wind.json").write_text(json.dumps({"station": "A", "readings": rows}))
    else:
        (out / "wind.csv").write_text("\n".join([",".join(rows[0])] + [",".join(x.values()) for x in rows]))
    notes.append(f"Wind in {unit}, direction is where it blows {'to' if to else 'from'}. Fire starts {str(day).replace('T', ' ')} UTC. Dates are day first.")

    flip = lambda r, c: ((63 - r if south else r) + first, c + first)
    fire, crews = [flip(int(r), int(c)) for r, c in m.ignition], [(u["id"], *flip(u["row"], u["col"])) for u in m.units]
    if rng.integers(0, 2):
        (out / "incident.json").write_text(json.dumps({"origin": [{"pos": [int(x) for x in p]} for p in fire],
                                                       "teams": [{"name": i, "pos": [r, c]} for i, r, c in crews]}))
    else:
        (out / "origin.csv").write_text("ROW,COL\n" + "\n".join(f"{r},{c}" for r, c in fire))
        (out / "teams.csv").write_text("team,ROW,COL\n" + "\n".join(f"{i},{r},{c}" for i, r, c in crews))
    (out / "notes.txt").write_text("\n".join(notes) + "\n")
    np.savez_compressed(answer / "answer.npz", elevation=m.elevation, fuel=fuel, density=m.density, moisture=m.moisture, touched=touched,
                        wind_time=m.wind_time, wind_uv=m.wind_uv, ignition=m.ignition, units=np.array([[u["row"], u["col"]] for u in m.units]))


if __name__ == "__main__":
    rng = np.random.default_rng(secrets.randbits(64))  # nobody knows this number
    for k in range(1, 6):
        package(rng, Path(sys.argv[1]) / str(k), Path(sys.argv[2]) / str(k))
