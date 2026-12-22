# Fireline

Fireline is a wildfire simulator and crew planner for Ooty Hacks 2026, Mission 01. It simulates a fire on a 64 x 64 map
(100 m cells, 10-minute steps), plays possible futures to compare attacking the fire with falling back to cut a line,
picks one, says why, and shows the same fire fought by simple dispatch next to it. It runs offline. For the Blackout bonus
it also estimates the hidden fire from unreliable sensor packets and forecasts new fire 30 and 60 minutes ahead. These are
simulations: Fireline must not be used to send real people.

![Fireline in 3D on imported Ooty terrain: nearest-crew dispatch on the left, the Fireline planner on the right](docs/demo_3d_ooty.png)

*The app on imported Ooty terrain in its 3D view: real elevation; the trees and flames are drawn by the app. Left, crews sent to the nearest fire; right, the Fireline planner. The 2D view and the Blackout page show the same 100 m grid cells the organisers' data uses.*

On 65 unseen computer-made fires it burned 12.4 ha on average, against 16.0 ha for sending the nearest crew: 29 wins,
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

## For judges: running the Blackout model on your own data

Our predictions for BLIND01 and BLIND02 (particle filter, all four targets, every checkpoint) are in
[submission/blackout_predictions.csv](submission/blackout_predictions.csv). To run the model on your own package:

```sh
PYTHONPATH=. .venv/bin/python tools/ps1_spread.py your_package.zip     # writes datasets/processed/ps1v3/predictions_filter.csv
```

`predictions_filter.csv` is the particle filter; `predictions.csv` from `tools/ps1.py` is our older model. On the
organisers' labelled fire the filter is clearly better; on two test fires that spread differently it over-predicted and
the older model scored better on most measures (see "Unseen test fires" below). The filter suits data that spread like
the organisers' fires. The package needs the same files and columns as the organisers' wind-shift package, the 64 x 64
grid, and one ignition cell per scenario in `scenario_catalog.csv`. A labelled CAL01 scenario is not needed: without it,
each sensor's false-alarm rate is measured from all scenarios' packets, without truth. Untested: other terrain, another
ignition cell, several ignitions. For maps in other formats use `fireline.importer` and the main app (below).

## What the problem statement asks, and where it is

Main brief (`PS1_1.pdf`), technical requirements:

| Requirement | Where in this repository | Status |
|---|---|---|
| Pre-processing: missing values, duplicates, inconsistent measurements, mixed formats | `fireline/importer.py` (CSV, JSON, NPZ, ASC, GeoTIFF; reports each fix), `tools/ps1.py` for the organiser files | Met. 5 of 5 packages with hidden random faults matched their answers |
| Ignition probability | `fireline/ai.py`, `fireline/ai_region.py`: new fire risk from satellite fire detections, weather and terrain | Met, modest accuracy (see Results) |
| Propagation and vulnerable regions under changing conditions | `fireline/engine.py`; vulnerable areas are the chance of burning in 6 h times land value; replans when the wind shifts | Met |
| Physics: elevation, slope, vegetation density, moisture, wind, weather | `fireline/engine.py` (PROPAGATOR wind and slope forms, Rothermel moisture curve) | Met in the simulator. Too slow against two real large fires (overlap 0.11 and 0.01) |
| Multi-agent coordination: movement limits, capacity, cooldown | `fireline/units.py`, `fireline/rollout.py`: crews walk around fire and water, slower uphill, cut one cell at a time, rest 30 min after 8 cells, keep 10 min of safety | Partly. One shared crew setting for all crews. The organisers' `core_reference/resources.csv` gives each unit `speed_m_per_min`, `capacity_cells` and `cooldown_min`; only each unit's start cell is read |
| Resource optimisation, high-risk regions first | `fireline/planner.py`: 24 possible futures, lines at 1, 2, 4 and 7 cells in 12 directions, least land value lost | Met |
| Interactive visualisation | `web/`: map with layers, crew movement, wind slider, approve or reject, research, fire-state and Blackout pages | Met |
| Baseline against optimised, identical initial conditions | `fireline/experiment.py`: random numbers depend only on fire, cell and neighbour, so every tactic meets the same fire | Met |

Constraints, evaluation and deliverables:

| Item | Status |
|---|---|
| 64 x 64 grid, 100 m cells, 10-minute steps, offline, software only | Met (whole app) |
| Mandatory use of the core simulation datasets | Mostly. `tools/ps1.py` reads terrain, thermal and weather packets, crews and checkpoints; `tools/ps1_spread.py` reads `historical_transitions.csv`. `core_reference/weather.csv` is unused because it has no scenario column; the per-scenario weather packets are used instead. Of `resources.csv` only start cells are read |
| Burned area and containment time | Met: measured on the same fires for both tactics (Results) |
| Resource consumption and unit travel distance | Partly: measured, but no clear saving with 6 crews; with 3 crews line cut fell from 3.3 to 2.8 km, walking showed no clear change |
| Adaptability to changing conditions | Met in simulation: replans every 30 minutes or when the wind changes by 2 m/s |
| Platform, reproducible pipeline, interface, comparison, documents | Met. A fresh clone reproduced every organiser prediction file byte for byte |

Blackout bonus (`PS1_THE_BLACKOUT_Participant_Release.pdf`):

| Objective | Where | Status |
|---|---|---|
| Reconstruct the hidden fire state from incomplete, conflicting observations | `tools/ps1_spread.py`: particle filter kept in line with the thermal readings that had arrived | Met; scored on one labelled fire only |
| Detect and manage unreliable multi-source data | `tools/ps1.py`: cleans delayed, repeated and faulty packets; each sensor's false-alarm rate is measured without truth | Met |
| Cell-level probabilities: burning now, burned so far, new within 30 and 60 minutes | `tools/ps1_spread.py`, `submission/blackout_predictions.csv` | Met; accuracy unknown on the blind scenarios |
| Only packets available by each checkpoint (arrival time, not measurement time) | `tools/ps1.py`, `tools/ps1_spread.py` | Met |
| Containment decisions under uncertainty with the existing crew limits | `fireline/planner.py` plans over 24 possible futures | Partly. The particle filter's fire state does not feed the planner, and per-unit limits are not read |
| CAL01 for development, BLIND01 and BLIND02 at the supplied checkpoints | `tools/ps1_spread.py` | Met |

## What is new here

1. **It chooses the tactic and says why.** It plays 24 possible futures with the crews moving, compares cutting lines
   further out with attacking directly, and shows the reason on the map. Most of the gain comes from planning a line
   further out; choosing between the two adds a little, clearly only with few crews.
2. **Every tactic meets the same fire.** The fire's random numbers depend only on fire, cell and neighbour, so the
   comparison measures the tactic, not luck.
3. **The planner never sees future wind.** It is not told the future wind, the fire's random numbers or hidden fuel
   speeds. The Blackout filter uses only the packets that had arrived by each checkpoint.
4. **A person approves.** Plans can wait for Approve or Reject.
5. **Held-out tests and a run-once scoring guard.** Test fires (seeds 1000 and above) are kept apart from all tuning,
   rules are written before results, losses are reported, and `tools/ps1_score.py` scores against
   `calibration_truth.csv` only with `--owner-approved`. Every layer is labelled organiser, observed, modelled or synthetic.
6. **A small learned model for the Blackout.** A logistic regression with 6 weights for the chance that a burning cell
   lights a neighbour in one step, plus a numpy particle filter.

## Edge-device compute

Measured on one laptop. Not tested on a Raspberry Pi, Jetson or any other small device.

| What | Measured |
|---|---|
| Blackout model, learned part | 6 weights, 511 bytes (`data/research/ps1_spread.json`); numpy only, no pickle |
| Blackout, all 15 checkpoints | 84 s on one laptop core, 304 MB peak RAM; 216 s in another run on the same laptop under load |
| Blackout with `--particles 200` | about 3 times faster, slightly lower accuracy |
| Planner | a new plan takes about one second |
| V0-lite, an earlier learned forecaster tried on the organiser package (`data/research/v0lite.pkl`) | 382 KB; it failed its own gate and is not used for the submission |

Reading the organiser package reuses `tools/ps1.py`, which imports pandas, scipy and the engine.

## Datasets used

| Purpose | Data | Source and licence |
|---|---|---|
| Training | `core_reference/historical_transitions.csv` from the organisers' Blackout package: 12,120 labelled spread steps from 120 scenarios, used to fit the 6 weights | Organisers' package (`PS1_THE_BLACKOUT_Wind_Shift_Datasets.zip`, not in git) |
| Training | VIIRS satellite fire detections around the Nilgiris, with weather, terrain, land cover and roads, for new fire risk | [data/nilgiris/README.md](data/nilgiris/README.md): NASA FIRMS; ERA5 through Open-Meteo (CC BY 4.0); Copernicus DEM; ESA WorldCover (CC BY 4.0); OpenStreetMap (ODbL) |
| Development | CAL01, the one labelled Blackout scenario | Organisers' package |
| Tuning | PT-FireSprd real fires: 57 fires of 2015 to 2021 | [data/real_fires/README.md](data/real_fires/README.md): PT-FireSprd v2.0 (CC BY 4.0) |
| Tuning | Synthetic fires, seeds 0 to 99 | Our own generator |
| Testing | Synthetic fires, seeds 1000 to 1099, held out from all tuning; 65 used after 35 died out before crews started | Our own generator |
| Testing | PT-FireSprd real fires: 48 fires of 2022 to 2024, one final test | [data/real_fires/README.md](data/real_fires/README.md) |
| Testing | New fire risk on fires of years it never saw (2024 and 2025 for the Ooty map) | [data/nilgiris/README.md](data/nilgiris/README.md) |
| Testing, no labels | BLIND01 and BLIND02; predictions in `submission/blackout_predictions.csv` | Organisers' package |
| Testing | Two generated fires the model never saw (`tools/make_test_fire.py 7` and `8`) | Our own generator; files in `datasets/processed/test_fires/`, not in git, reproducible from the seed |
| Map | Ooty terrain from GeoTIFF files | [data/nilgiris/README.md](data/nilgiris/README.md) |

Other datasets the team surveyed, with their terms, are described in [datasets/README.md](datasets/README.md).

### Unseen test fire

`tools/make_test_fire.py 7` and `8` make two fires the model never saw, on the same map: a random start, a wind shift,
four sensors with their own hit and false-alarm rates, delays, a drone blackout over half the map, a satellite gap,
repeated packets, mixed units and bad values. They are grown by a separate cell model (the wind and slope forms of the
engine), not by the learned model. Overlap (IoU at 0.5), older model against filter:

| Target | Fire 7 | Fire 8 |
|---|---|---|
| Burning now | 0.28 against 0.10 | 0.15 against 0.13 |
| Burned so far | 0.64 against 0.55 | 0.47 against 0.60 |
| New fire within 30 min | 0 against 0.04 | 0 against 0.08 |
| New fire within 60 min | 0 against 0.09 | 0 against 0.11 |

The filter found more of the fire but expected far too much (on fire 7, 1,678 new cells within 60 minutes summed over the
five checkpoints, against 968 real ones), so its Brier skill was strongly negative (-0.47 to -0.67) where the older
model's stayed slightly positive. Its 6 weights learned how the organisers' fires spread; these fires spread differently.
The test fires come from our own generator, so they show the risk, not how the organisers' hidden data behave.

## Results

Main test: synthetic fires never used for tuning (seeds 1000 to 1099), one frozen setting. 35 of 100 died out before
crews started and are left out for every tactic. Gains are hectares saved against the nearest-crew rule, with a 95% range.

| Case | No action | Nearest crew | Fireline | Gain | Wins / losses / ties |
|---|---|---|---|---|---|
| 6 crews | 55.6 | 16.0 | 12.4 | 1.5 to 6.6 | 29 / 11 / 25 |
| 3 crews | 55.6 | 28.1 | 16.6 | 6.2 to 17.9 | 38 / 8 / 19 |
| 6 crews, half speed | 55.6 | 40.0 | 29.0 | 6.5 to 16.0 | 37 / 11 / 17 |
| 6 crews, double speed | 55.6 | 8.8 | 8.2 | 0.3 to 1.0 | 17 / 5 / 43 |

| Claim | Number | Test |
|---|---|---|
| Contained sooner | 303 against 316 min (6 crews); 372 against 400 min (3 crews) | same test, fires that both sides contained |
| Line cut and walking | 6 crews: no clear difference; 3 crews: line cut 2.8 against 3.3 km, walking not clear | same test |
| No crew caught | 0 with 6 crews | same test; but when fuels burn faster than believed, crews were caught 33 times over 69 fires (50 for nearest crew) |
| Where new fires start, Ooty | the riskiest 5% of places and days held 37% of 244 fresh fires (21% for the older recipe); AUC 0.83 | fires of 2024 and 2025 |
| Blackout fire state, burned so far, CAL01 | overlap (IoU) 0.52 to 0.82; true cells found 52% to 94% | the one labelled scenario, also used for development |
| Blackout forecast, new fire within 60 min, CAL01 | true cells found 0% to 39%; IoU 0 to 0.25 | as above |

Choosing between tactics: with 6 crews the gain over "always fall back" was 0.3 ha, not certain (-0.4 to 0.9); with
3 crews 1.6 ha (0.2 to 3.3). Full tables, the real-fire tests and the Ooty runs: [docs/REPORT.md](docs/REPORT.md).

## Accuracy, honestly

- **Per-cell accuracy is not quoted on purpose.** Predicting "no new fire" everywhere already scores 91 to 95% on three of
  the four Blackout targets, so it says nothing. We use overlap (IoU), share found, share right, average precision and
  Brier skill.
- **Blackout:** one labelled fire, used both to choose the method and to report its score. The blind scenarios have no
  answers here, so their accuracy is unknown. The forecasts weaken as the fire grows: overlap for new fire within 60
  minutes falls from 0.42 at 3 h to 0.15 at 11 h. Precision on burned so far fell from 0.98 to 0.87, and "burning now"
  is slightly worse than predicting no fire on the Brier score.
- **Unseen test fires:** the filter over-predicts on fires that spread differently from the organisers' (section above).
- **Physics against real fires:** too slow against two real large fires (overlap 0.11 and 0.01). A faster physics on 48
  real fires found where fire goes better than a simple guess but made fires 2.3 times too large, failing our own size
  limit. It is not in the app.
- **New fire risk** is a modest edge: its risk levels are about a third too low overall.
- **Research forecaster:** learned from Portuguese fires, did not pass its own qualification rules, untested in India.
- **Crews:** fuel speeds, crew speeds and cutting times are starting values, not Nilgiris measurements.

## Architecture

Drawn in Lucidchart from the code as it is.

![Architecture flow](docs/architecture/1_architecture_flow.png)
From data collection to a decision on the map, and the test that checks it.

![Dataset pre-processing](docs/architecture/2_dataset_preprocessing.png)
Each fault in the organiser files and what is done about it; only data that had arrived by a checkpoint is used.

![Complete architecture](docs/architecture/3_complete_architecture.png)
The six layers and their files. Dashed boxes are the Blackout bonus, which runs beside the main app and does not feed the planner.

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
PYTHONPATH=. .venv/bin/python tools/ps1.py            # older model: predictions.csv
PYTHONPATH=. .venv/bin/python tools/ps1_spread.py     # particle filter: predictions_filter.csv
PYTHONPATH=. .venv/bin/python tools/blackout_live.py  # data for the page
.venv/bin/python -m fireline.server                   # then open http://127.0.0.1:8000/blackout.html
```

`tools/ps1.py` cleans the delayed sensor packets, estimates what is burning, writes `datasets/processed/ps1v3/predictions.csv`
and adds "Imported map: ps1" to research mode (`--app` also adds it to the simulator). It learns nothing from the package
and does not read `calibration_truth.csv`. `tools/ps1_spread.py` learns from the package's `historical_transitions.csv`,
then runs a particle filter: 400 fires grown from the known ignition with the wind that had arrived, kept in line with the
thermal readings that had arrived by each checkpoint, then grown 30 and 60 minutes ahead with the newest wind.
Assumptions: a cell burns for 6 steps; a burning cell reads hot with chance 0.65; each source's false-alarm rate is
measured without truth; no chance is reported as exactly 0 or 1. The 0.65 and the choice of this method were made on CAL01;
results change little for 0.55 to 0.75 or another random seed. `tools/blackout_live.py` reads the CAL01 answers to score
the live page, which shows both models and, for CAL01, the truth for each checkpoint and target.

![Blackout live page on unseen test fire 7, 11 h after ignition: new fire within 60 minutes, older model, particle filter and the answer](docs/architecture/blackout_live_page.png)

**Experimental** fire-state estimate and front velocity, judged on simulated fires only: `PYTHONPATH=. .venv/bin/python
tools/state_demo.py`, then open `datasets/processed/state/demo.html`. In the running app: `/state.html`.

## Check it yourself

```
.venv/bin/pytest -q
.venv/bin/python -m fireline.experiment --seeds 0-99 --policies none nearest planner --out runs/my_check
```

To check the whole demo without a browser, start the server and run `.venv/bin/python tools/check_demo.py`.
Seeds 1000 and above are test fires, kept apart from all tuning; every use is logged in `PROGRESS.md`. `config.yaml`
holds every setting, `runs/` the saved results of the main tests.

## Repository layout

```
fireline/     the app: engine, crews, planner, importer, risk models, server
web/          the pages: simulator, research, fire state, Blackout
tools/        scripts: organiser package, Blackout filter, test fires, evaluations, data download
tests/        automated tests and their small fixtures
config.yaml   every tunable setting
data/         maps, models and real-fire sets the app loads (sources in each README)
datasets/     the team's survey of candidate datasets, with small samples
runs/         saved results of the main tests, cited in docs/REPORT.md
submission/   Blackout predictions for BLIND01 and BLIND02
training/     saved regional risk model runs
docs/         REPORT.md, ANSWERS.md, architecture diagrams, demo video, engineering report
docs/tracks/  research protocols, written before each run, and their evidence
docs/v5/      later fire-state experiments, with results that did not qualify
PLAN.md, PROGRESS.md   the build plan and the log of every test-seed use
```

## Data and credits

Map data and its licences: [data/nilgiris/README.md](data/nilgiris/README.md), [data/real_fires/README.md](data/real_fires/README.md).
Packages used: NumPy, SciPy, Numba, pandas, scikit-learn, joblib, FastAPI, Starlette, Pydantic, uvicorn, websockets,
PyYAML, httpx and pytest, all under BSD, MIT or Apache style licences. Built with the help of AI coding tools.
