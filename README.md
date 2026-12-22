# Fireline

**Fireline knows when to fight the fire and when to fall back.**

It simulates a wildfire on a 64 x 64 map (100 m cells, 10-minute steps), tests attacking the fire against falling back to cut
a line, picks the better one, says why, and shows the same fire fought by simple dispatch next to it. It runs offline.

![Fireline on the demo fire](docs/demo.png)

On 65 unseen computer-made fires it burned **12.4 ha** on average, against **16.0 ha** for sending the nearest crew: 29 wins,
11 losses, 25 ties. How, and where it does not help: [docs/REPORT.md](docs/REPORT.md). Likely questions:
[docs/ANSWERS.md](docs/ANSWERS.md).

## Install

Needs Python 3.12 or newer, and the internet once, for the packages.

Linux and macOS:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m fireline.server
```

Windows:

```
py -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m fireline.server
```

Open <http://127.0.0.1:8000>. The very first start takes up to a minute or two while the engine is compiled. Do it before
the demo; after that you can switch the network off. If the port is taken, add another: `-m fireline.server 8001`.

## The five-minute demo

| Minute | Do | Say |
|---|---|---|
| 0 | Open the page. "Fire 29, the demo fire" opens in 3D, 2 hours after the fire began. Drag to turn it, then switch **3D** off. | The same fire twice, with the same six crews. Left: each crew goes to the nearest fire edge. Right: Fireline. It says FALL BACK, and why. |
| 0:30 | Speed 4×, then **Play**. Press **Pause** when the clock shows about 5 h. | Watch the call change between FALL BACK and ATTACK as the fire changes. |
| 1:15 | Set "Wind from" to north (slider fully left), strength about 8. | The wind turns. Fireline plans again in about a second, from what it can see. It is never told the future wind. |
| 1:45 | **Play** to 12 h. | Compare the two burned areas: about 40 ha against about 90, a little different each time you turn the wind. This fire was chosen to show the difference; we come to the average. |
| 2:15 | Layer list, next to the stacked squares: Chance of burning, then Vulnerable areas. | Where the fire may go in 6 hours, and where that would cost most. |
| 2:45 | Pick "Ooty · Imported terrain". Switch **3D** on, zoom and drag. Layer: New fire risk. **Map key** explains the colours. | Real heights, land cover and roads around Ooty, from GeoTIFF files. The single trees are drawn for looks. The risk is learned from 14 years of satellite fire detections. The fire and crews are invented. |
| 3:30 | Pick "Fire 21, very large". Play to about 3 h, Pause, switch **3D** and **Auto approve** off, set the wind to south, strength about 8. | The plan now waits for a person: Approve, Reject or another choice. |
| 4:15 | Open **Test results**. | The average over unseen fires, wins and losses. Nearest crew is just as good on small calm fires. Fireline helps when crews are few or the wind is strong. Scroll to the two real fires: our fire is too slow there, and we say so. |

To start a fire again, pick another scenario and come back. If something breaks, show `docs/demo.mp4`.

## Use your own map

```
.venv/bin/python -m fireline.importer --peek your_file.csv
.venv/bin/python -m fireline.importer your_settings.yaml --out data/your_map.npz
```

Copy [data/example/import.yaml](data/example/import.yaml) and change names and units. CSV, JSON, NPZ, ASC and GeoTIFF work.
Save Excel sheets as CSV first. The importer prints what was wrong, fixed and assumed. Restart the server to see the map.
For detailed 3D terrain from your own GeoTIFFs, see "Offline 3D terrain" in [data/nilgiris/README.md](data/nilgiris/README.md).

## Research mode (experimental)

Open <http://127.0.0.1:8000/research.html>, or the link at the top of the demo page. It forecasts where a fire may spread in
1 to 12 hours from timestamped perimeters and weather, falls back to a distance-only model when weather is missing or old,
and abstains without a usable perimeter. **Not for firefighting.** It learned from Portuguese fires, did not pass its
qualification rules and is untested in India: [docs/tracks/REPORT.md](docs/tracks/REPORT.md).

With your own map and weather:

```
.venv/bin/python -m fireline.importer your_settings.yaml --out data/theirs.npz
.venv/bin/python -m fireline.research --example map:theirs > updates.json
.venv/bin/python -m fireline.research map:theirs updates.json --horizon 3
```

`updates.json` holds the records: put in your perimeter cells and weather. Without `gust_ms`, `days_since_rain` and
`rain_30d_mm` it uses the distance-only fallback. The page has a form for the same values.

## The organisers' wind-shift package

With `PS1_THE_BLACKOUT_Wind_Shift_Datasets.zip` in this folder:

```sh
PYTHONPATH=. .venv/bin/python tools/ps1.py
```

It cleans the delayed sensor packets, estimates what is burning, writes forecasts to
`datasets/processed/ps1v3/predictions.csv` and adds "Imported map: ps1" to research mode. `tools/ps1.py --app` also adds it
to the simulator (restart the server). Nothing is learned from the package and `calibration_truth.csv` is not read.
`tools/ps1_score.py` scores against it only with `--owner-approved`. **Forecast accuracy on this data is weak** (one diagnostic on CAL01),
and the 30-minute figures rest on an assumption: see `docs/tracks/REPORT.md`.

**Experimental** fire-state estimate and front velocity, judged on simulated fires only: `PYTHONPATH=. .venv/bin/python
tools/state_demo.py`, then open `datasets/processed/state/demo.html`. In the running app: `/state.html`.

## Check it yourself

```
.venv/bin/pytest -q
.venv/bin/python -m fireline.experiment --seeds 0-99 --policies none nearest planner --out runs/my_check
```

To check the whole demo without a browser, start the server and run `.venv/bin/python tools/check_demo.py`.
Seeds 1000 and above are test fires, kept apart from all tuning. `config.yaml` holds every setting, `runs/` every saved result.

## Data and credits

Map data and its licences: [data/nilgiris/README.md](data/nilgiris/README.md), [data/real_fires/README.md](data/real_fires/README.md). Packages used: NumPy, SciPy, Numba, pandas,
scikit-learn, joblib, FastAPI, Starlette, Pydantic, uvicorn, websockets, PyYAML, httpx and pytest, all under BSD, MIT or Apache style licences.
Built with the help of AI coding tools.
