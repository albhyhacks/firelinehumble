# Fireline

**Fireline knows when to fight the fire and when to fall back.**

It simulates a wildfire on a 64 x 64 map (100 m cells, 10-minute steps), tests attacking the fire against falling back to cut
a line, picks the better one, says why, and shows the same fire fought by simple dispatch next to it. It runs offline.

![Fireline in 3D on imported Ooty terrain: nearest-crew dispatch on the left, the Fireline planner on the right](docs/demo_3d_ooty.png)

*The app on imported Ooty terrain in its 3D view: real elevation; the trees and flames are drawn by the app. Left, crews sent to the nearest fire; right, the Fireline planner. The 2D view and the Blackout page show the same 100 m grid cells the organisers' data uses.*

On 65 unseen computer-made fires it burned **12.4 ha** on average, against **16.0 ha** for sending the nearest crew: 29 wins,
11 losses, 25 ties. How, and where it does not help: [docs/REPORT.md](docs/REPORT.md). Likely questions:
[docs/ANSWERS.md](docs/ANSWERS.md).

## At a glance

| | |
|---|---|
| **Problem** | Ooty Hacks PS1: wildfire spread prediction and resource coordination on a 64 x 64 grid of 100 m cells, 10-minute steps, offline |
| **What it does** | Cleans messy fire, weather and terrain data, predicts where fire starts and spreads, plans where crews cut lines, shows it live, and proves the gain against a baseline on the same fires |
| **Run it** | `.venv/bin/python -m fireline.server`, then <http://127.0.0.1:8000> (install below) |
| **Live model comparison** | <http://127.0.0.1:8000/blackout.html>, after the three commands in [The organisers' wind-shift package](#the-organisers-wind-shift-package) |
| **Proof** | `docs/REPORT.md` (every number from a saved run in `runs/`, losses included), 266 automated tests |

### For judges: running the Blackout model on your own data

Our predictions for BLIND01 and BLIND02 (particle filter, all four targets, every checkpoint) are in
[submission/blackout_predictions.csv](submission/blackout_predictions.csv). To run the model on your own package:

```sh
PYTHONPATH=. .venv/bin/python tools/ps1_spread.py your_package.zip     # writes datasets/processed/ps1v3/predictions_filter.csv
```

`predictions_filter.csv` is the particle filter; `predictions.csv` from `tools/ps1.py` is our older model. On the
organisers' labelled fire the filter is clearly better; on two test fires that spread differently it over-predicted and
the older model scored better on most measures (see "Unseen test fires" below). The filter suits data that spread like
the organisers' fires. The package needs the same files and columns as the organisers' wind-shift package, the 64 x 64
grid, and one ignition cell per scenario in `scenario_catalog.csv`. A labelled CAL01 scenario is not needed: without it, each sensor's false-alarm rate
is measured from all scenarios' packets, without truth. Untested: other terrain, another ignition cell, several ignitions.
For maps in other formats use `fireline.importer` and the main app (below).

### Architecture

Drawn in Lucidchart from the code as it is.

**1. Architecture flow**: from data collection to a decision on the map, and the test that proves it.

![Architecture flow](docs/architecture/1_architecture_flow.png)

**2. Dataset pre-processing**: every fault the organiser files contain and what is done about it. Only data that had
arrived by a checkpoint is used at that checkpoint.

![Dataset pre-processing](docs/architecture/2_dataset_preprocessing.png)

**3. Complete architecture**: the six layers and the files that implement them. Dashed boxes are the Blackout bonus,
which runs beside the main app and does not feed the planner.

![Complete architecture](docs/architecture/3_complete_architecture.png)

### What the problem statement asks, and where it is

| Requirement in the PS1 brief | Where in this repository | Status |
|---|---|---|
| Pre-processing of missing, duplicate, inconsistent and mixed data | `fireline/importer.py` (CSV, JSON, NPZ, ASC, GeoTIFF; reports each fix), `tools/ps1.py` for the organiser files | Met. 5 of 5 packages with hidden random faults matched their answers |
| Ignition probability | `fireline/ai_region.py`: new fire risk from satellite fire detections, weather and terrain | Met, modest accuracy (below) |
| Propagation and vulnerable regions under changing conditions | `fireline/engine.py`, chance of burning in 6 h times land value; replans when the wind shifts | Met |
| Physics: elevation, slope, vegetation density, moisture, wind, weather | `fireline/engine.py` (PROPAGATOR wind and slope, Rothermel moisture) | Met; too slow against two real large fires (overlap 0.11 and 0.01) |
| Multi-agent coordination: movement limits, capacity, cooldown | `fireline/units.py`, `fireline/rollout.py`: crews walk around fire and water, slower uphill, cut one cell at a time, rest 30 min after 8 cells, keep 10 min of safety | Partly: the app uses one setting for all crews; the per-unit speed, capacity and cooldown in the organisers' `resources.csv` are not read yet, only each unit's start cell |
| Blackout: containment decisions under uncertainty | The planner plans over 24 possible futures, but from its own simulated observations | Partly: the particle filter's fire state does not feed the planner yet |
| Resource optimisation | `fireline/planner.py`: 24 possible futures, lines at 1, 2, 4 and 7 cells in 12 directions, least land value lost | Met |
| Interactive visualisation | `web/`: 3D map, layers, wind slider, approve or reject, research, fire-state and Blackout pages | Met |
| Baseline against optimised, identical initial conditions | `fireline/experiment.py`: random numbers depend only on fire, cell and neighbour, so every tactic meets the same fire | Met |
| 64 x 64 grid, 100 m cells, 10-minute steps, offline, software only | Whole app | Met |
| Core simulation datasets used | `tools/ps1.py` reads terrain, thermal and weather packets, crews and checkpoints; `tools/ps1_spread.py` reads `historical_transitions.csv` | Mostly: `core_reference/weather.csv` has no scenario column, so the per-scenario weather packets are used instead; of `resources.csv` only each unit's start cell is read |
| Deliverables: platform, reproducible pipeline, interface, comparison, documents | This repository; a fresh clone reproduced every organiser prediction file byte for byte | Met |

### What is new here

1. **It chooses the tactic and says why.** Instead of sending each crew to the nearest flames, it plays 24 possible futures
   with the crews moving, compares cutting lines further out with attacking directly, and shows the reason on the map. Most
   of the gain comes from planning a line further out; choosing between the two adds a little, clearly only with few crews.
2. **Fair by construction.** The fire's random numbers depend only on fire, cell and neighbour, so every tactic meets exactly
   the same fire, and the comparison measures the tactic, not luck.
3. **It never sees the future.** The planner is not told the future wind, the fire's random numbers or hidden fuel speeds.
   The Blackout filter uses only the sensor packets that had arrived by each checkpoint.
4. **A person stays in charge.** Plans can wait for Approve or Reject.
5. **Every number can be checked.** Held-out test fires (seeds 1000 and above), rules written before results, losses
   reported, a scoring script that runs only once, and every layer labelled organiser, observed, modelled or synthetic.
6. **Small enough for an edge device.** The Blackout spread model is 6 learned weights (511 bytes) plus a numpy particle
   filter: all 15 checkpoints in 84 s on one laptop core with 304 MB of RAM (216 s in another run on the same laptop
   under load), or about 3 times faster with `--particles 200`. Not yet run on a Raspberry Pi or Jetson.

### Results we stand behind

| Claim | Number | Test |
|---|---|---|
| Less land burned than nearest-crew dispatch, 6 crews | 12.4 against 16.0 ha, about 22% less; 29 wins, 11 losses, 25 ties | 65 unseen synthetic fires |
| Less land burned, 3 crews | 16.6 against 28.1 ha, about 41% less; 38 wins, 8 losses | same fires |
| Contained sooner | 303 against 316 min (6 crews); 372 against 400 min (3 crews) | same fires |
| No crew caught | 0 with 6 crews | same fires; but when fuels burn faster than believed, crews were caught 33 times over 69 fires (50 for nearest crew) |
| Where new fires start, Ooty | the riskiest 5% of places and days held 37% of 244 fresh fires (21% for the older recipe); AUC 0.83 | fires of 2024 and 2025 |
| Blackout fire state, burned so far | overlap with the truth (IoU) 0.52 to 0.82; true cells found 52% to 94% | CAL01, the one labelled scenario, used for development |
| Blackout forecast, new fire within 60 min | true cells found 0% to 39%; IoU 0 to 0.25 | CAL01, as above |

### Accuracy, honestly

- **Per-cell accuracy is not quoted on purpose.** Predicting "no new fire" everywhere already scores 91 to 95% on three of
  the four Blackout targets, so it says nothing. We use overlap (IoU), share found, share right, average precision and
  Brier skill.
- **Blackout:** one labelled fire, used both to choose the method and to report its score. The blind scenarios have no
  answers here, so their accuracy is unknown. The forecasts weaken as the fire grows: overlap for new fire within 60
  minutes falls from 0.42 at 3 h to 0.15 at 11 h. Precision on burned so far fell from 0.98 to 0.87, and "burning now" is slightly worse than predicting no fire on
  the Brier score.
- **Unseen test fires:** `tools/make_test_fire.py 7` and `8` make two fires the model never saw, on the same map: a
  random start, a wind shift, four sensors with their own hit and false-alarm rates, delays, a drone blackout over half the
  map, a satellite gap, repeated packets, mixed units and bad values. They are grown by a separate cell model (the wind and
  slope forms above), not by the learned model. Overlap (IoU at 0.5), older model against filter:

  | Target | Fire 7 | Fire 8 |
  |---|---|---|
  | Burning now | 0.28 against 0.10 | 0.15 against 0.13 |
  | Burned so far | 0.64 against 0.55 | 0.47 against 0.60 |
  | New fire within 30 min | 0 against 0.04 | 0 against 0.08 |
  | New fire within 60 min | 0 against 0.09 | 0 against 0.11 |

  The filter found more of the fire but expected far too much (on fire 7, 1,678 new cells within 60 minutes summed over
  the five checkpoints, against 968 real ones), so its Brier skill was strongly negative (-0.47 to -0.67) where the older model's stayed slightly positive. Its
  6 weights learned how the organisers' fires spread; these fires spread differently. The test fires come from our own
  generator, so they show the risk, not how the organisers' hidden data behave. The app's own engine was tried first as
  the generator, but its fires hardly spread on this map: its fuels stop burning at a moisture of 0.30 and most of this
  map is wetter.
- **Physics against real fires:** too slow against two real large fires; a faster physics on 48 real fires found where
  fire goes better than a simple guess but made fires 2.3 times too large, failing our own size limit.
- **Research forecaster:** learned from Portuguese fires, did not pass its own qualification rules, untested in India.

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
to the simulator (restart the server). `tools/ps1.py` learns nothing from the package and does not read `calibration_truth.csv`;
`tools/ps1_spread.py` below learns from the package's `historical_transitions.csv`, and `tools/blackout_live.py` reads the
CAL01 answers to score the live page.

Live comparison page, from a fresh clone with the zip in this folder:

```sh
PYTHONPATH=. .venv/bin/python tools/ps1.py            # current model: predictions.csv
PYTHONPATH=. .venv/bin/python tools/ps1_spread.py     # particle filter: predictions_filter.csv (about 1.5 min)
PYTHONPATH=. .venv/bin/python tools/blackout_live.py  # data for the page
.venv/bin/python -m fireline.server                   # then open http://127.0.0.1:8000/blackout.html
```

The page shows the current model, the filter and, for CAL01, the truth side by side for each checkpoint and target, plays
through time, and scores both live in the browser as you move the cut-off.

![Blackout live page on unseen test fire 7, 11 h after ignition: new fire within 60 minutes, older model, particle filter and the answer](docs/architecture/blackout_live_page.png)
`tools/ps1_score.py` scores against it only with `--owner-approved`. **Forecast accuracy on this data is weak** (one diagnostic on CAL01),
and the 30-minute figures rest on an assumption: see `docs/tracks/REPORT.md`.

**Improved fire state and forecast, from the package's own data (22 Dec):** `PYTHONPATH=. .venv/bin/python
tools/ps1_spread.py` writes `datasets/processed/ps1v3/predictions_filter.csv` (same columns; `predictions.csv` is not
changed). It learns the chance that a burning cell lights a neighbour in one step from the package's
`core_reference/historical_transitions.csv` (12,120 labelled transitions from 120 scenarios; a logistic regression with 6
weights in `data/research/ps1_spread.json`, 511 bytes), then runs a particle filter: 400 fires grown from the known
ignition with the wind that had arrived, kept in line with the thermal readings that had arrived by each checkpoint, then
grown 30 and 60 minutes ahead with the newest wind. The forecasting code is numpy only, with no pickle; reading the
package reuses `tools/ps1.py`, which imports pandas, scipy and the engine. `--particles 200` runs about 3 times faster for
small devices, slightly less accurate. Assumptions: a cell burns for the estimator's own burn-duration estimate (6 steps);
a burning cell reads hot with chance 0.65; each source's false-alarm rate is measured without truth; no chance is reported
as exactly 0 or 1. On CAL01 (development data, which the brief allows): the spread weights never saw it, but the 0.65 and
the choice of this method were made on it; results change little for 0.55 to 0.75 or another random seed. Overlap (IoU)
at a 0.5 cut-off: burning now 0.05 to 0.28, burned so far 0.52 to 0.82, new within 30 minutes 0 to 0.11, new within 60
minutes 0 to 0.25. Worse: precision on burned so far (0.98 to 0.87), and the Brier skill of burning now (+0.02 to -0.02)
and of new within 30 minutes (below V0-lite's). One labelled fire: a diagnostic, not a promise for the blind scenarios.
All 15 checkpoints take about 87 s on one laptop core and 304 MB of RAM.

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
