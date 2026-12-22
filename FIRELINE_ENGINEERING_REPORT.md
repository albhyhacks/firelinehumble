# Fireline: engineering report (final delivery, 22 December 2026)

Research and simulation prototype for Ooty Hacks 2026, Mission 01. **Not for firefighting, evacuation or any life-safety decision.**
Nothing here has been validated on an Indian fire, and **no operational readiness is claimed**. The 90% accuracy target was
**not reached** and is not claimed. No comparison with the organisers' own model exists, so no superiority is claimed.

How to read the numbers: every figure comes from a saved run in `runs/` or `docs/**/evidence/`; the file is named next to it.
**[SIM]** marks results on simulated fires or simulated sensors. **[REAL]** marks results on real fires or real satellite detections
(Portugal, Nilgiris), none of which were Indian wildfire operations data. Simulated results are never real-world accuracy.

---

## 1. Problem and objectives

The brief ("The Fireline"): simulate a wildfire on a 64 x 64 grid of 100 m cells with a 10-minute decision step, decide when to attack a fire
directly and when to fall back and cut a line, say why, and show on unseen fires that the choice beats simple dispatch. The pitch line:
*"Fireline knows when to fight the fire and when to fall back."* Rules the project set itself (`CLAUDE.md`): the planner never sees the future
(true future wind, seed, hidden fuel speeds); only `world.py` changes state; no invented results; development seeds 0-99 and test seeds 1000-1099
kept apart (every use of the test seeds is logged in `PROGRESS.md`); offline at runtime; every tunable value in `config.yaml`.

Later phases added three goals: (1) ignition risk, (2) fire-state estimation from fallible sensor packets and 30/60-minute spread forecasting
(the organisers' "PS1 The Blackout, Wind Shift" package), (3) reliability, offline use and honest evidence. Target set by the owner for the
last phase: 90% meaningful accuracy on spatial IoU, precision and recall (not pixel accuracy).

## 2. Initial architecture and baseline performance (19-20 Dec)

| Part | Files | What it does |
|---|---|---|
| Snapshot format | `fireline/snapshot.py` | one `.npz` + JSON: elevation, fuel class, density, moisture, non-burnable mask, value, wind by time, unit positions; validated |
| Fire engine | `fireline/engine.py` (Numba) | event-queue spread, hashed randomness per (seed, cell, neighbour), stateless `simulate(...) -> ignition_time[64,64]` |
| World, crews | `world.py`, `units.py`, `policies.py` | crews move, cut lines, rest; the only place state changes |
| Planner | `planner.py`, `rollout.py` | choices: keep plan, direct attack, cut a line; 24 forecast fires per choice; replans every 30 min or on a wind change |
| Server and screen | `server.py`, `web/` | FastAPI + WebSocket, plain HTML/JS canvas; no build step, no CDN |
| Data and AI | `ai.py`, `ai_region.py`, `importer.py` | ignition model, importer for user maps |

**Engine formulas** (`PLAN.md`, Module 1; values in `config.yaml`): spread speed = base[fuel] x wind x slope x damping (m/min, limited 0.01-100);
wind factor `exp(0.1783 w)` with w the wind along the spread direction; slope factor `exp(+/-3.533 tan(a)^1.2)`; moisture ratio `r = moisture/0.30`,
damping `1 - 2.59r + 5.11r^2 - 3.52r^3` (0 when r >= 1); chance of spreading to a neighbour `(1 - (1 - p[fuel] density)^g) damping`, g = clip(wind x slope, 0.3, 3);
ignition time = now + distance / speed. Fuels: grass 2.0 m/min (p 0.475, burns 30 min), shrub 2.3 (0.375, 60), dry forest 2.3 (0.30, 120),
plantation 3.3 (0.35, 120), shola 1.0 (0.25, 120). These are starting values, not Nilgiris measurements.

**Baseline results [SIM]** (`PROGRESS.md`, files in `runs/`):

| Check | Result |
|---|---|
| 3,500 six-hour fires, gate under 2 s | 0.07 s (maps), 0.79 s (20 m/s storm), `runs/module1_tests.txt` |
| Dev seeds 0-99, none vs nearest dispatch | none 57.1 ha, nearest 33.8 ha; 55 wins, 0 losses, 14 ties, `runs/dev_baseline.json` |
| **Module 3 gate**, test seeds 1000-1099, 6 crews, planner vs nearest | 12.42 vs 16.03 ha (gain 95% range 1.51 to 6.6); worst tenth 38.71 vs 58.43; 29 wins, 11 losses, 25 ties, `runs/gate_6_crews.json` |
| Same, 3 crews | 16.57 vs 28.14 ha (6.22 to 17.91) |
| Same, half / double crew speed | 29.03 vs 39.97 ha; 8.17 vs 8.75 ha |
| Replan after a wind change | 0.80-0.83 s in the browser (limit 3 s) |
| Whole demo with no network | played to 12 h in a container without network, `runs/module4_offline.txt` |
| Demo fire 29 (chosen to show the difference), versioned fixture | 39 vs 100 ha, identical over two runs, `runs/demo_fire_v2.json` (the older 43 ha fixture does not reproduce, even at its own commit) |

Caveats recorded then: the gate average leans on a few big fires (one of 65 gave 78 of the 235 ha saved); on the Ooty map (real ground, invented fire, 2 m/s wind)
planner and nearest tie (5.56 vs 5.36 ha, gain -0.09, range -0.22 to 0.04); **choosing between attack and fall back helps clearly only with 3 crews** (16.57 vs 18.18 vs 25.34 ha;
with 6 crews its rule was not met: 12.42 vs 12.71 vs 15.98 ha, gain over always falling back 0.29, range -0.37 to 0.86).

## 3. Development phases, in order

| Phase | Dates | Outcome |
|---|---|---|
| Modules 1-4: engine, crews, planner, demo | 19 Dec | gates passed (above) |
| Module 5: importer, ignition model, self-correcting forecast | 20 Dec | importer passes 5 of 5 blind messy packages; self-correction **failed its rule and was removed** |
| Modules 6-7: demo, 3D terrain, advice, real fires | 20 Dec | advice on waiting passed; attack deadline, fewer crews, crews in reserve **failed and were dropped**; real-fire engine tests below |
| Tracks A/B/C and Programme 2 (A3-A9, P3-P12) | 21 Dec | independent evaluator, frozen splits, sealed holdout; calibration NO-GO; P3, P4 NO-GO; research mode built |
| Organiser package ingestion, state v3, CAL01 diagnostic | 21-22 Dec | truth-fitted pipeline quarantined; new truth-free pipeline; one approved CAL01 diagnostic |
| State estimator v4 + front velocity | 22 Dec | passed on simulation; frozen and packaged |
| v5 programme M1-M5 | 22 Dec | data audit, censoring audit, arrival-time estimator v5 (not qualified) |
| v5.1, diagnostics, v5.2, v5.3 | 22 Dec | one focused cycle each; none qualified; diagnostics locate the limit |
| Final qualification, report, delivery | 22 Dec | this document |

The git history has 141 commits before this branch and follows these phases (`git log --reverse`).

## 4. Ignition prediction

**Data** (`data/nilgiris/README.md`, `manifest.json`): NASA FIRMS VIIRS 375 m detections 2012-2025; ERA5 weather through Open-Meteo (CC BY 4.0; a 25 km model, weak in mountain wind);
Copernicus WorldDEM-30 elevation; ESA WorldCover 2021 (CC BY 4.0); OpenStreetMap roads and stations (ODbL). All fetched once by `tools/get_nilgiris.py`; Fireline never goes online.
A detection is the first satellite sighting of a fire, not its start. Detections within 1 km and 2 days are one fire; days with 90% cloud or more are dropped.
**Fuel assumption** (not measured): grassland is grass, shrubland is shrub; forest with dry-season NDVI below 0.45 is dry forest; other forest is plantation (the faster class); fields under 0.45 grass, greener ones the slowest class.

**Model** (`fireline/ai.py`, `ai_region.py`): a gradient-boosted classifier on a table of fresh fires and random place-days; features include terrain (height, relief, slope components), land cover and greenness,
distance to roads, built-up share, vapour-pressure deficit, 7/30/90-day rain and VPD, day of year, weekday and **fire history** from earlier years only (`past_1km/3km/8km`, `recent_region`, `recent_5km`).
Learned on 2012-2021, sized and calibrated on 2022-2023, scored on 2024-2025.

| Result [REAL, detections] | Value | File |
|---|---|---|
| First model vs a simple one, 2024-25, 386 fires | AP 0.0492 (0.0341 to 0.0693) vs 0.0422; guessing 0.0196 | `runs/ignition_model.json` |
| Region model with fire history vs old recipe, 244 fresh fires | AP 0.097 vs 0.048 (gain 0.024 to 0.081); riskiest 5% holds 37% vs 21%; AUC 0.833 vs 0.718 | `runs/ignition_region.json` |
| Ours vs the UI branch's regional model, 319 fires | AP 0.0494 vs 0.0172 (guess 0.0184) | `runs/model_comparison.json` |
| P5/P9 leak audit: model with day-before weather only (A0) | AP 0.108 (2017-23), 0.090 (2024-25) vs shipped 0.113 / 0.097: **no measurable loss, no gain**; with all features served day-before, AP 0.131 on 2022-23 | `docs/tracks/evidence/P5`, `P9` |

Root causes found: the shipped model used weather that is not known at issue time (leak removed, I08); static layers (2021 land cover, 2019-21 greenness) post-date fires before 2022, so earlier-year scores know the land slightly ahead of time (I34);
shuffling the fire-history feature drops AP from 0.097 to 0.040, i.e. much of the skill is geographic memory. 0.097 AP is a ranking measure, **not** "83% accuracy". Calibration by year ranges from 0.77 to 1.82 predicted per detection.

## 5. Fire-state estimation

Goal: from timestamped, fallible sensor packets (readings per cell: value, event step, available step, source) estimate which cells are burning now and which are affected so far.

### 5.1 Organiser package compatibility and restrictions
`PS1_THE_BLACKOUT_Wind_Shift_Datasets.zip` (repo root, **never committed, in `.gitignore`**, sha256 ecc1ed79b0552878ba48b84152e3237c7b8b811c6aa6060655dc225bc7123e08).
Scenarios CAL01 (has `calibration_truth.csv`), BLIND01 and BLIND02 (no truth here). Cells are 64 x 64 at 100 m, 15 checkpoints (5 per scenario), 61,440 prediction rows per candidate.
Rules we followed: *do not fit, calibrate, tune or select models on its outcomes; do not train on organiser evaluation data*. Therefore:
- The first pipeline (fitted on `calibration_truth.csv`) is **quarantined** (`tools/quarantine/ps1_truth_fitted.py` raises on import; `docs/tracks/evidence/PS1/QUARANTINE.md`); its figures are not results.
- CAL01 had been scored by earlier versions before the diagnostic was designed, so it is not an untouched test. One diagnostic scoring of frozen v3 predictions was approved by the owner and run once (`tools/ps1_score.py` refuses to run without approval and has a run-once guard). It was not rescored.
- BLIND01/BLIND02 never scored. The 49 sealed Portuguese holdout fires (`docs/tracks/holdout.json` lists IDs only) were never scored (`tools/holdout_score.py` has never run).
- The organisers' output format is unknown; our files follow the columns of `calibration_truth.csv` (`tools/verify_predictions.py`: 61,440 rows, 15 checkpoints, cell ids in order, chances 0-1, none on unburnable cells, 30 min not above 60 min, hashes match). They are kept outside git.

### 5.2 v3 (`tools/ps1.py`, `front`): hot-reading and connectivity rule
Treating every hot reading as fire gave speckle over the whole map. v3 expects false readings, keeps one connected fire, and assumes half the readings inside a fire are hot (the real rate near a front proved 15-25%).
Truth-free gate: AUC of foretelling a held-out sensor's hot readings (last 6 steps, CAL01 inputs): burning 0.487 -> 0.595 (DRONE_A), 0.515 -> 0.627, 0.517 -> 0.604, 0.555 -> 0.582. This shows sensors agreeing with each other, not agreement with the fire.

### 5.3 CAL01 diagnostic (approved, once; exposed data, not validation)
From the estimated state, 60-min average precision: distance-only 0.163, V0-lite 0.211 (base rate 0.087); from the **true** state 0.750 and 0.571. The state estimate itself: affected-so-far AP 0.851 (base 0.356),
burning-now AP 0.197 (base 0.074); it misses 3331 of 6930 affected cells; **54% of the 60-minute forecast mass lay on cells that had already burned**. Conclusion: the dominant bottleneck is the fire-state estimate
(AP 0.16 from the estimated state against 0.75 from the true state); second, every model expects 38-88% too little new area. (`docs/tracks/evidence/PS1v3/scores.json`, `decomposition.json`; one fire, five checkpoints, no uncertainty range given.)

### 5.4 v4 (`tools/fire_state.py`): sector hidden Markov model [SIM]
In 16 directions from the ignition the front's distance over time is a hidden Markov chain; the burning band depth is unknown; each sensor's hot-reading rates are estimated from packets that had arrived.
A first design (one chain per cell) collapsed on development fires and was replaced by the pooled sector chain. Front velocity (`fire_state.carry`) carries the front speed into the forecast.
40 test fires (seeds 1000-1039, synthetic travel-time fires, frozen code): affected IoU 0.738 vs v3 0.459 (gain 0.279, 95% 0.224 to 0.336); burning IoU 0.262 vs 0.155; area error 0.123 vs 0.520; all four criteria passed (`docs/tracks/evidence/STATE/test.json`).
Front velocity (seeds 2000-2039): 60-min Brier skill 0.122 vs 0.034, 30-min 0.070 vs 0.018, still 64% of the true new area.
Robustness (12 fires per case): v4 beats v3 in all seven cases, but with irregular fronts it is barely better on burning cells and with one sensor only the state is poor under both (`robust.json`). Weaknesses: one front from the ignition, spot fires missed, barriers not respected.
v4 is the **frozen, experimental comparison mode** (tag `fireline-frozen` = c91f303); not the default.

### 5.5 v5: arrival-time particle filter (`tools/arrival.py`) [SIM]
Each particle is a full story of the fire: start time, base speed, wind and slope gains, three fuel speed offsets, three burn durations, per-source clock offsets, up to three extra origins (spot fires) and a 6 x 6 smooth irregularity field.
Fire reaches a cell by the **quickest path over burnable cells** (Dijkstra in Numba), so barriers block it. Each source has its own 6-bin reading table for unburned / burning / burned cells (source-specific reliability), refitted by EM from the weighted particles.
Particles are weighted by the arrived readings with tempered SMC (ESS 0.30), a staged search (global parameters first, then irregularity and spots), a reading may belong to its cell or a 4-neighbour (position tolerance). Forecast: four future-speed draws per particle, 3-cell blur and 0.7 scale set on development seeds.
A first version collapsed to a ten-cell fire (it never beat a one-cell fire under the prior tables); fixed on development seeds with the position tolerance, a burned-state prior similar to unburned, and the staged search.
Independent simulator **SIM2** (`tools/sim2.py`): a stochastic cellular automaton with wind, slope, three fuels with different burn durations, embers, barriers with gaps, changing wind and moisture, 1-3 ignitions, four sensor kinds with gain/bias/noise, clock offsets, glint false alarms, blackouts, delays and lost packets.
Test seeds 1000-1029, once (`docs/v5/evidence/M2/test.json`): affected IoU v3/v4/v5 0.418/0.375/0.485, burning IoU 0.104/0.122/0.193, spot recall 0.0/0.001/0.057. **Not qualified**: barrier false alarms not lower than v4's; serial time 28.8 s (limit 20 s); with one source's values inverted v5 scored 0.30 vs v4 0.41 (`docs/v5/M2_RESULTS.md`).

### 5.6 v5.1, diagnostics, v5.2, v5.3 [SIM]
- **v5.1** (`arrival51.py`): per-source upside-down flag, outlier floor, barrier-aware reading tolerance, cluster spot proposals, fused Numba posterior (profiled: a quarter of the time was dispatch overhead). Fresh world X (faster fires, more barriers, three ignitions, noisier sensors), seeds 5000-5029: affected IoU 0.381 vs v5 0.394 and v4 0.189; passes the same gates as v5, **no gain over v5**; inverted-source case passes (0.407 vs v4 0.376, v5 0.352) (`V51_RESULTS.md`).
- **Diagnostics** (`DIAG_RESULTS.md`): estimator seed SD 0.12 of IoU within one fire (about 430 fire-steps needed to resolve a 0.01 difference); picking the best-fitting of five runs gives 0.494 vs 0.438; only 41% of affected cells are ever read after they ignite;
  a burned cell vs unburned from one reading: AUC 0.63; 69% of spot components never had a hot reading near them; **with complete noise-free readings v5.1 reaches only 0.57 while the plain union of hot readings reaches 0.999**; on the actual readings a dilated hot-union scores 0.45 vs v5.1's 0.47.
  Ablations: the combination of v5.1's changes is not better than none; the sign flag helps (+0.042), the outlier floor trades 0.02 IoU for fewer false alarms.
- **v5.2** (`arrival52.py`, evidence first): best of two v5.1 runs by log-likelihood, then cells near hot readings become affected (accepted near the model's own fire or in solid clusters). World X, seeds 7000-7059: affected IoU **0.544** vs v5.1 0.383, v4 0.242, hot-union 0.394; spot recall 0.31; calibration 0.098 vs 0.195 (v4).
  Passes 10 of 12 gates; fails original barrier gate 5 (0.102 vs 0.040) and time (36.7 s vs 20 s) (`V52_RESULTS.md`). Base world 7100-7129: 0.610 vs v4 0.442.
- **v5.3** (`arrival53.py`, `forecast53.py`): one 48-particle run plus a bounded second run, four-direction barrier-respecting expansion. Seeds 7200-7239: affected IoU 0.532 vs v5.2 0.558, v4 0.283, v5.1 0.438; time 18.1 s; barrier excess -0.002 (v5.2 +0.004); fails gate 13 (IoU vs v5.2, lower end -0.038 vs allowance -0.03) and original gate 5 (0.062 vs 0.040) (`V53_RESULTS.md`).

**Sensor fusion in short:** per-source reading tables (reliability), sign flag (inverted source), clock-offset parameters, an outlier floor (3% of readings follow no pattern), tolerance to position error, and a final evidence layer that overrides the model where hot readings cluster. Noise itself matters little (random noise 0 to 0.2 changes IoU by 0.01);
bias, glint false alarms and delays matter more, and **coverage** matters most (IoU 0.37 / 0.54 / 0.70 / 0.79 at 5% / 10% / 25% / 50% of cells read; revisit every 3 / 6 / 12 steps: 0.79 / 0.70 / 0.56; `docs/v5/evidence/V53_coverage_noise.json`; these are estimator-dependent, not ceilings).

## 6. Spread forecasting (30/60 minutes and longer)

### 6.1 The product engine against real fires [REAL, Portugal]
Real fires (PT-FireSprd v2.0, Benali et al., CC BY 4.0; CORINE land cover; ERA5 weather): the untuned engine gave 26 ha against 208 real (Monchique 2018) and 23 against 642 (Vila Real 2022); real fronts 8 and 12 m/min against ours 2.4 and 1.1.
Branch `physics` (dry-day speeds) on 57 tuning fires: AP 0.436 vs the distance-only guess 0.273 (gain 0.16, 0.12 to 0.21), area 0.83 of real; a damp-fuel fix failed its rule twice. **Final test on 48 untouched fires (2022-2024, opened once): AP 0.414 vs 0.227, overlap 0.212 vs circle 0.155 - passes on place, FAILS on size** (median area 2.33 of real, limit 2). The shipped engine is unchanged.
The historical replay audit found 79.2% of 5,846 observed new burnable cells unreachable in the mapped durations (arrival too late in 93.1% of those): the engine's crossing times, not an artificial cap, are the dominant limit.

### 6.2 Learned forecaster V0 and benchmarks [REAL, Portugal]
145 fire progressions built (`tools/build_progressions.py`); `docs/tracks/holdout.json` lists 49 sealed fires (IDs only, never scored) and 106 development fires, 99 of which entered benchmark G. Purged folds by start date (1 day / 10 km purge), horizons 1/3/6/12 h, 75 fires, 571 cases (350 with growth). Tree models on distance, hours, wind, terrain and fire-weather features (V0; V1 adds spread direction, upwind distance, path terrain; V3 isotonic calibration).
Baseline = final (`docs/tracks/REPORT.md`): **V0 IoU 0.144, Brier skill 0.148**; wind ellipse 0.121 / -0.379; frozen engine 0.123 / -0.314; distance only 0.100 / 0.022; persistence 0.063 / 0.051. V0's gain over the wind ellipse (-0.000 to 0.048) and engine (-0.005 to 0.048) is not established.
**P3 NO-GO** (IoU on fixed horizons and forward in time); **P4 growth-aware candidate NO-GO** (two of eight gates; IoU 0.136, skill -0.020 vs V0). A3 calibration of the physical engine: NO-GO on Brier and runtime. 80% intervals cover 79% cross-fold and 69% forward in time: **not reliable**, printed as such.
Fallbacks implemented (`tools/forecaster.py`): three tiers (V0 / distance only / abstain), missing or stale weather drops to distance only, shrinking or absent perimeters abstain; p95 0.89 s with log checks.

### 6.3 Censoring audit (v5, M1) [REAL, Portugal]
Of 73 eligible 30-minute cases 53 extend beyond the fire's last mapped time; of 100 eligible 60-minute cases 56 do (`docs/v5/CENSORING.md`). Training or scoring on assumed "no growth" in these would mistake unobserved growth for none. Observed 60-minute cases: 44 from 30 fires (26 with growth); V0 IoU 0.133, AP 0.346 there.
**M3 (learned correction) is blocked by its own data gate** (needs at least 50 incidents with observed 60-minute pairs): nothing was trained.

### 6.4 30/60-minute forecasts from estimated states [SIM]
Development seeds 300-323, world X (`V53_RESULTS.md`): front velocity from the **true** state scores 60-minute AP 0.486 (Brier skill 0.255); from the **estimated** state 0.142 (-0.21), even with the true speed. v5.1's ensemble scores 0.165 / 0.041; v5.3's 30/60-minute output on test 0.148 vs v5.1 0.140.
Reading: the forecast is limited by where the front is believed to be (sensor coverage and revisit time), not by the speed model. On CAL01 the same shortfall appeared with real packets of one fire (AP 0.16 from the estimate vs 0.75 from the true state).

## 7. Crew coordination

Planner (`planner.py`): lines are arcs around the fire (12 headings x stand-off 1, 2, 4, 7 cells x half-widths 40, 75, 110 degrees, plus a full ring), 4-connected so fire cannot leak through diagonals;
crews are assigned to lines by `scipy.optimize.linear_sum_assignment`; lines that cannot be finished before the forecast fire arrives are dropped; each choice is scored with 24 shared random six-hour forecasts holding the current wind (an early 33-fire trial found no gain from planning over many winds);
direct attack is simulated step by step; replans every 30 min, on a wind change or when all crews are free, switching only for a gain of at least 3%; an explanation names the choice, the runner-up, hectares saved against no action and the share of forecasts in which it held.
Safety margin 10 min (no crew caught, closest call 7.6 min). Results: section 2. Honest limits: the crew-choice rule failed with 6 crews, crew safety depends on believed fuel speeds (crews are caught when fuels burn faster than believed), and the Ooty map shows no benefit at low wind.
Advice features: waiting cost forecast (6.4 vs 6.0 ha, rank correlation 0.58, passed); attack deadline, fewer crews and crews in reserve failed their rules and were dropped.

## 8. Datasets: sources, licences, preprocessing, usability

| Dataset | Source / licence | Use | Status |
|---|---|---|---|
| VIIRS fire detections 2012-25 | NASA FIRMS | ignition labels | in git (processed) |
| ERA5 weather via Open-Meteo | Copernicus / CC BY 4.0 | ignition and real-fire weather | in git (daily CSV) |
| WorldDEM-30, WorldCover 2021, CORINE 2018, OSM | Copernicus terms, CC BY 4.0, EEA, ODbL | terrain, fuel assumption, roads | processed layers; large regional rasters not in git |
| PT-FireSprd v2.0 (Benali et al., doi 10.5281/zenodo.16279793) | CC BY 4.0 | real progressions; 106 development fires listed, 49 sealed | 3 demo fires in git; full set rebuilt by tools, not in git |
| Organiser package | restricted, evaluation only | compatibility, inputs-only gates, one approved CAL01 diagnostic | **never in git** |
| GOFER (Zenodo 14642378) | CC BY 4.0 | hourly, 2 km satellite-derived (proxy, label tier B) | downloaded, not in git; not used for training |
| FireSpread_MedEU (18200075), PyroStack (20434804, 31.7 GB, not fetched), NIROPS, RxCADRE, FLAME 3 | CC BY / CC0, some inaccessible | audited | RxCADRE/NIROPS/FLAME 3 blocked (403 / login); requests stopped on instruction |
| FireMan-UAV-RGBT (Zenodo 12773422) | CC BY 4.0 | 15,004 JPEG frames, fire/no-fire; **no temperatures, no map position** | MD5 verified; detector use only |
| IGNITE subset (Hugging Face) | CC BY 4.0 | 5 radiometric thermal frames (`C = DN*0.04-273.15`, saturates at 189.6 C, background median 48-70 C) | sensor-reading shape only |
| Konza arrival rasters (SJSU) | **licence not stated**; folder also holds WRF-SFIRE model files, so rasters may be model output | one burn | not used |

Normalisation: grids are 64 x 64 at 100 m with row 0 north; wind is stored as `u` (towards east) and `v` (towards north); input directions are "from", clockwise from north (`u = -s sin d`, `v = -s cos d`); elevation m, slope degrees, moisture fraction, speed m/min, area ha.
Labels are tiered: A real truth, B proxy (satellite-derived, never interpolated into 30/60-minute labels), C simulated (state-estimator gates only). **No dataset pairs sensor readings with 30/60-minute progression for enough incidents** (44 observed 60-minute cases from 30 fires; 50 incidents needed), so no learned model was trained on sensor data; all v4/v5.x constants were set on **simulated** development seeds.

## 9. Baseline versus candidate: state estimation [SIM unless stated]

| World, seeds | v3 | v4 | v5 | v5.1 | v5.2 | v5.3 | hot-union |
|---|---|---|---|---|---|---|---|
| base, 1000-1029: affected IoU | 0.418 | 0.375 | 0.485 | - | - | - | - |
| X, 5000-5029 | 0.110 | 0.189 | 0.394 | 0.381 | - | - | - |
| X, 7000-7059 | 0.141 | 0.242 | 0.412 | 0.383 | **0.544** | - | 0.394 |
| X, 7200-7239 | - | 0.283 | 0.451 | 0.438 | 0.558 | 0.532 | 0.407 |
| base, 7100-7129 | 0.390 | 0.442 | 0.560 | 0.539 | 0.610 | - | 0.394 |

(v4 and v3 on different simulators score differently: on the first synthetic travel-time fires v4 reached 0.738, which favours its smooth-front assumption.) Real-input check, no truth: v5 is level with v4 for burning cells and ahead for affected cells (held-out sensor AUC, `docs/v5/evidence/M2/sensors.json`).
Qualification status: none of v5, v5.1, v5.2, v5.3 passed all declared gates (`docs/FINAL_QUALIFICATION.md`). Estimator seed noise (0.12) means differences under about 0.03 on 30-40 fires are not resolved.

## 10. What worked, what failed, and why

**Worked:** deterministic hashed-randomness engine and fair paired experiments; the planner on 3 and 6 crews against nearest dispatch [SIM]; the Nilgiris ignition ranking (AP 0.097, 2.0x a simple recipe) [REAL detections]; the importer; offline operation; fallback and abstention; a truth-free input gate;
v4's pooled-sector state estimator and front velocity [SIM]; the arrival-time model with barriers; the evidence-first layer (v5.2), spot recall 0.31 [SIM]; per-source sign flag.
**Failed (root cause):** self-correcting forecast (no gain, noise); damp-fuel and size fix on real fires (engine speeds 3-10x too low; size error remains); P3/P4 learned spread (IoU 0.14: weak features, label uncertainty, quiet cases mostly unverified); A3 calibration (Brier and runtime); first v5 SMC (prior tables favoured a 1-cell fire); v5 with an inverted source (tables start from "hot means fire");
v5.1 (the five changes together are not better than none; a two-reading rule made spot recall worse); the original barrier gate (compares with v4, which flags few cells everywhere, so it does not isolate barriers); front-velocity heads on the estimated state (state error dominates).
**Root-cause summary:** (1) where the front is believed to be (sensor coverage and revisit time), (2) estimator multimodality and false alarms, (3) engine speed/size calibration on real fires, (4) lack of data pairing readings with short-interval progression.

## 11. Regression, performance, offline operation, reproducibility

- Full suite at the last run: **263 passed, 3 skipped, 1 failed**. The skips are research tests that need `rasterio`. The failure is `tests/test_engine.py::test_speed_gate_3500_fires_under_2_seconds[storm]`: 2.16-2.58 s against 2 s on this machine in six reruns, while the `maps` case takes 0.2 s; the same code measured 0.79 s (storm) and 0.07 s (maps) on 20 Dec, about 2.9 times faster. The CPU governor was `powersave`. **Unresolved and not shown to be the cause**; the gate is unchanged (`docs/FINAL_QUALIFICATION.md`).
- Clean clone of the delivery branch: 263 passed, 4 skipped, 0 failed (the speed gate passed there under sustained load); the extra skip needs `data/ignition_research.joblib`, excluded from git and rebuilt by `tools/p9.py`. `check_demo.py` exit 0 with the network guard.
- Inference time: v4 about 0.7-0.9 s per checkpoint; v5 28.8 s serial worst case (27-31 s with 8 parallel workers); v5.2 36.7 s serial; v5.3 18.1 s serial (median 4.8 s); v5.2 and v5.3 timings are for the six fires of the time gate. Product planner decision under 2 s; the wind-change replan 0.8 s.
- Offline: `tools/check_demo.py` exit 0 with every non-local connection blocked; research and v5.x tests (31) pass in the same guard; no outside resource in `fireline/` or `web/`.
- Reproducibility: fixed seeds throughout; every evaluation harness refuses to rerun used test seeds (`evidence/*/test*.json` exist); seeds used are listed in `PROGRESS.md` and the v5 protocols. **v5.3 caveat:** its second run depends on wall-clock time (under 6 s), so it can differ across machines and loads; v5.2, v5, v5.1 and v4 are deterministic given seeds. Numba compile on first start takes up to two minutes.
- Tested seeds already consumed (new candidates need fresh seeds): M2 1000-1029 and 3000-3011; v5.1 5000-5029 and 6000-6011; v5.2 7000-7059, 7100-7129, 8000-8007; v5.3 7200-7239, 8100-8105.

## 12. Limitations and the accuracy gap

1. **Simulated evidence only** for every v4-v5.3 claim; the simulators were written by the same designer as the estimators. No real fire with sensor readings and 30/60-minute truth was available.
2. **The 90% target is far away.** Best simulated affected-area IoU is 0.54-0.61 (v5.2); burning-cell IoU about 0.15-0.23; 60-minute new-area AP about 0.15 (Brier skill about 0.05) from estimated states. Real-data forecasting IoU is about 0.14 (V0).
3. **Controlled isolation** (v5.2, dev seeds): noise-free values at the same coverage 0.639 vs actual 0.546; dense coverage 0.766; dense noise-free 0.78; the union of hot readings on complete input 0.999. So 0.78 is **not** a ceiling; the model's false alarms and fixed hot rule bind.
4. Barrier handling: the original gate is not satisfied by any v5 candidate; the barrier excess is near 0 for v5.3.
5. Engine speeds and sizes on real fires are off (size error up to 2.3x; real fronts 8-12 m/min against 1-2.4); the ignition model's 2024-25 AP 0.097 is a ranking, ranges unreliable forward.
6. The product planner shows no benefit at low wind (Ooty) and relies on believed fuel speeds.
7. Organiser output format, sensor error rates, burn duration, and whether CAL01 truth may be fitted remain unknown.
8. Engine speed test fails on this machine's present power state (section 11).

## 13. Future research roadmap (ordered)

1. Get real data that pairs sensor readings with progression: RxCADRE and NIROPS by browser, one full IGNITE sequence (cooling curves), organiser data after approval; then re-open M3 with the 50-incident gate.
2. A deterministic, direct-evidence state estimator: evidence (hot readings, with per-source thresholds learned) first, model for gaps and spots only; define a barrier-specific gate in advance; at least 100 fires per comparison and repeated seeds per fire.
3. Cheaper search: fit-based selection of runs (+0.056 IoU in the diagnostic), faster likelihood, a fixed rule on problem size instead of wall-clock for a second run.
4. Sensor planning: coverage and revisit time are the strongest levers (section 5.6); quantify coverage-versus-IoU curves on real flight patterns.
5. Calibrated forecasts: put uncertainty on the front position and propagate it; evaluate against observed progressions only, never assumed "no growth".
6. Engine physics: fit fuel speeds and the size correction on many real fires with temporal and geographic folds, then retest on the sealed holdout **only after owner approval and a qualified candidate**.

## 14. Install, run, demonstrate, reproduce

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt            # Python 3.12; internet once, for packages
.venv/bin/python -m fireline.server                   # demo http://127.0.0.1:8000 (first start compiles for up to two minutes)
.venv/bin/python tools/check_demo.py                  # scripted demo check, with the server running (add the port if not 8000)
.venv/bin/pytest -q                                   # regression suite
```
Research mode: `http://127.0.0.1:8000/research.html`, comparison of v3 and v4 on simulated fires: `/state.html`; `python -m fireline.research --list`.
Offline demo of the forecaster: `PYTHONPATH=. python tools/demo_forecast.py`; state demo: `PYTHONPATH=. python tools/state_demo.py`.
The v5 evaluations, all offline (each takes minutes to an hour; the test runs refuse to repeat used seeds):

```
PYTHONPATH=. python tools/m2_eval.py dev ; PYTHONPATH=. python tools/m51_eval.py dev ; PYTHONPATH=. python tools/m52_dev.py ; PYTHONPATH=. python tools/m53_dev.py
PYTHONPATH=. python tools/diag.py variance|information|spots|ablate|select|ceiling      # diagnostics, docs/v5/evidence/DIAG
PYTHONPATH=. python tools/diag_cov.py ; PYTHONPATH=. python tools/diag_union.py          # coverage, noise, hot-union baseline
PYTHONPATH=. python tools/m53_eval.py test X                                               # refuses: seeds 7200-7239 already used
```
Package: `sh tools/package.sh` writes `dist/fireline-<commit>.tar.gz` (never overwrites; `dist/` is not in git). The frozen release is git tag `fireline-frozen` (c91f303) on the owner's machine. The organisers' zip is not in git; put it in the repository root to enable the organiser views.

## 15. Where the evidence is

`PROGRESS.md` (results log, test-seed log, decisions), `docs/tracks/REPORT.md`, `TRACKER.md`, `ISSUES.md`, `PROTOCOL_*.md` (rules written before runs), `docs/v5/` (M1 data audit, censoring, M2, v5.1, diagnostics, v5.2, v5.3, `FINAL_QUALIFICATION.md`, protocols, evidence JSON),
`docs/handover/` (earlier handover and engineering plan), `runs/` (saved runs), `data/research/` (V0 models, with hashes).
