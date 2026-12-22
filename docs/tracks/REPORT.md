# Fireline: baseline versus final, 21 December 2026

Research results only. **Nothing here is ready for operational use**, and nothing has been tested on an Indian fire.
"Baseline" is what existed when the five-hour window began (about 21:00 IST); "final" is what exists now.

## Summary

- **Spread forecasting accuracy did not improve.** V0 is still the best candidate on Portuguese fires. P4 failed.
- **On the organisers' data the forecast is weak** (one exposed fire): the fire-state estimate is the main cause.
- **Ignition accuracy did not improve.** A data leak was removed; the corrected inputs are now served correctly.
- **New and working:** an experimental research mode in the app, user maps and weather, fallback and abstention, offline.
- **Uncertainty ranges are not reliable** forward in time, and are printed as such.
- The default engine, planner and shipped ignition model behave as before. The sealed fires were not scored.

## Spread forecasting (development fires, Portugal, archived replay)

Fixed horizons of 1, 3, 6 and 12 h, purged folds, 75 fires, 571 cases (350 with growth). Source: `evidence/P3/results_F.json`.

| Model | IoU | Brier skill | Note |
|---|---|---|---|
| **V0, baseline and final** | **0.144** | **0.148** | research candidate |
| Wind ellipse | 0.121 | -0.379 | |
| Frozen product engine | 0.123 | -0.314 | |
| Distance only | 0.100 | 0.022 | the forecaster's fallback |
| Persistence | 0.063 | 0.051 | |

V0's overlap gain over the wind ellipse (95% -0.000 to 0.048) and over the engine (-0.005 to 0.048) is not established.

P4, on its primary set (550 cases, 21 satellite-contradicted quiet cases removed; `evidence/P4/results.json`):

| Model | IoU | Brier skill | Calibration error |
|---|---|---|---|
| V0 | 0.144 | 0.146 | 0.0053 |
| P4 growth-aware | 0.136 | -0.020 | 0.0075 |

An ablation of P4 (no area step) reached 0.155 and 0.163. It was seen only after the run, so it is not adopted.

## Ignition risk (Nilgiris; `evidence/P5/results.json`)

| Model | Average precision 2017-23 | 2024-25 (second look) | Uses weather not yet known |
|---|---|---|---|
| Baseline (shipped) | 0.113 | 0.097 | yes |
| Final research model (A0) | 0.108 | 0.090 | no |

Difference not distinguishable from zero in either period. Three other candidates failed their gate. Calibration by year
ranges from 0.77 to 1.82 predicted per detection for both.

## Updates, fallback and uncertainty (`evidence/P6/`)

| | Baseline | Final |
|---|---|---|
| Takes timestamped weather and perimeter updates | log and checks only | yes, `tools/forecaster.py` |
| Missing or old weather | no rule | distance-only tier |
| No usable perimeter, shrinking fire, altered model file | no rule | abstains |
| Forecast time | p95 0.27 s (model path) | p95 0.89 s (with log checks) |
| 80% new-area range | none | covers 79% cross-fold, 69% forward: **failed** |

Replay of all 571 cases through the log gives exactly the benchmark's chances. In replay, weather 6 h old drops Brier skill
from 0.148 to 0.041, and a perimeter one map old drops IoU from 0.149 to 0.100.

## After P8

**Ignition (P9, `evidence/P9/`).** Served: day-before weather with all features, AP 0.131 on 2022-23, where every static
layer predates the day. Without land cover, greenness and roads it falls to 0.090, so that model was rejected. Before 2022
the layers are later than the fires (I34).

**Research mode (P10, P11).** <http://127.0.0.1:8000/research.html> and `python -m fireline.research`.

**Organiser package.** Replaced by the accuracy sprint below.

**Demo fixture (P12).** `runs/demo_fire_v2.json` (39 vs 100 ha, identical over two runs). The 43 ha file is unchanged; it
does not reproduce even at its own commit (`runs/demo_fire_versions.md`).

## Accuracy sprint (about 23:00 to 00:30): the organisers' package

**No accuracy claim is made for the organisers' data.** The one scoring there is the diagnostic below, and no organiser
model or score is available to compare with.

**Rule change.** The first pipeline was fitted on `calibration_truth.csv`. It is quarantined (`evidence/PS1/QUARANTINE.md`)
and its figures are not results. The current one learns nothing from the package. CAL01 scores of earlier versions had
been seen before it was designed, so a CAL01 score is not an untouched test. BLIND01 and BLIND02 have no truth here.

**Audit and gaps.** `PS1_AUDIT.md`.

**State estimate (the main defect found).** Treating every hot reading as fire gave speckle over the whole map. The
replacement expects false readings and keeps one connected fire (`PROTOCOL_PS1V2.md`, addendum 2). Its gate used inputs
only: AUC of foretelling a held-out sensor's readings, last 6 steps, CAL01.

| Held-out source | Old state, burning | New state, burning |
|---|---|---|
| DRONE_A | 0.487 | 0.595 |
| DRONE_B | 0.515 | 0.627 |
| GROUND_A | 0.517 | 0.604 |
| SAT_A | 0.555 | 0.582 |

This shows better agreement between sensors, not agreement with the fire. The level is still low.

**60-minute candidates on independent real fires** (Portugal, 100 one-hour cases, 65 fires, 43 with growth;
`evidence/H1/`, `evidence/V0lite/`):

| Model | IoU | Brier skill | Average precision |
|---|---|---|---|
| No spread | 0 | 0 | |
| Persistence | 0.071 | 0.039 | 0.150 |
| Product engine | 0.119 | -0.385 | |
| Wind ellipse | 0.109 | -0.382 | |
| **Distance only (primary)** | **0.095** | **0.008** | **0.193** |
| V0-lite (only inputs the package has) | 0.116 | 0.053 | 0.325 |
| V0 (needs inputs the package lacks) | 0.122 | 0.062 | 0.330 |

V0-lite missed its gate: its gain over distance only is 0.045 in Brier skill (95% -0.071 to 0.177) and 0.021 in IoU
(-0.026 to 0.080). It stays experimental. V0 at this horizon has precision 0.19 and recall 0.41.
These cases have one perimeter map per fire state and do not represent the organisers' sensors or terrain.

**30 minutes.** Derived from the 60-minute chance by assuming a constant rate. No data here supports or tests it.

**Frozen predictions.** `datasets/processed/ps1v3/`, hashes in `evidence/PS1v3/manifest.json`; 61,440 rows per candidate,
at most 0.15 s per checkpoint. `tools/ps1_score.py` refuses to run without the owner's approval.

## CAL01 diagnostic (22 Dec, approved by the owner, run once)

**Previously exposed data, not independent validation.** One fire, five checkpoints, neighbouring cells strongly alike, so
no uncertainty range is given. No organiser rules were found that permit or forbid it. Nothing was retrained,
recalibrated, selected or promoted from it. Hashes, scenarios, checkpoints, cell ids and burnable cells were checked
first. All figures: `evidence/PS1v3/scores.json`; burnable cells, five checkpoints pooled.

**New area from the estimated state.** IoU is at a 0.2 threshold.

| Model | 30 min AP | 30 min skill | 30 min IoU | 60 min AP | 60 min skill | 60 min IoU |
|---|---|---|---|---|---|---|
| No spread | 0.046 | 0.000 | 0.000 | 0.087 | 0.000 | 0.000 |
| Distance only (primary) | 0.096 | 0.017 | 0.000 | 0.163 | 0.030 | 0.000 |
| Engine | 0.046 | -0.010 | 0.003 | 0.087 | -0.008 | 0.002 |
| V0-lite (experimental) | 0.128 | 0.044 | 0.023 | 0.211 | 0.069 | 0.078 |

A random ranking has AP equal to the base rate: 0.046 and 0.087. The primary's chances never reach 0.2, so its map of
cells to expect is empty.

**From the true present state** (same spread models):

| Model | 30 min AP | 30 min skill | 60 min AP | 60 min skill | 60 min IoU | 60 min expected / true new cells |
|---|---|---|---|---|---|---|
| Distance only | 0.617 | 0.060 | 0.750 | 0.096 | 0.000 | 201 / 1693 |
| Engine | 0.419 | 0.208 | 0.524 | 0.222 | 0.291 | 256 / 1693 |
| V0-lite | 0.359 | 0.229 | 0.571 | 0.374 | 0.404 | 1044 / 1693 |

**State estimate itself.**

| Target | AP | Base rate | Precision at 0.5 | Recall at 0.5 |
|---|---|---|---|---|
| Affected so far | 0.851 | 0.356 | 0.983 | 0.519 |
| Burning now | 0.197 | 0.074 | 0.399 | 0.058 |

**Dominant bottleneck: the fire-state estimate.** It misses 3331 of 6930 affected cells and almost all burning ones.
So 54% of the primary's 60-minute forecast mass sits on cells that had already burned
(`evidence/PS1v3/decomposition.json`). With the true state, ranking rises from AP 0.16 to 0.75.
**Second: amount of spread.** Even from the true state every model expects too little new area (38% to 88% short).

A likely cause of the first, not tested: the v3 rule assumes half the readings inside a fire are hot, while the inputs
showed 15 to 25% near the front (seen before scoring).

**Recommendations, in order, none run:**

1. Ask the organisers for the sensor detection and false-alarm rates, how long a cell burns, the exact meaning of
   `burning_now`, and whether CAL01 truth and `historical_transitions.csv` may be fitted on.
2. Replace the fixed hot-rate rule with one estimate of each cell's arrival time over space and time, its rates estimated
   from the inputs. Develop and gate it on simulated fires with injected sensor errors, not on CAL01.
3. After the state: carry the front speed seen in successive estimates into the forecast, to close the area shortfall.
4. Test the result on data never scored (BLIND fires by the organisers, or new fires). Another CAL01 score would be
   weaker evidence still.

V0-lite has the best figures here. It is not promoted: this is exposed data and it failed its gate on independent fires.

## State estimator v4 (22 Dec, after the CAL01 diagnostic): experimental

**Simulated fires only.** Nothing below is real-world accuracy, CAL01 was not scored again, and the organiser default and
frozen v3 predictions are unchanged. Criteria were declared first (`PROTOCOL_STATE.md`).

**Method** (`tools/fire_state.py`). In 16 directions from the ignition, the front's distance over time is a hidden Markov
chain; the depth of the burning band is unknown; each sensor's hot-reading rates are estimated from the packets that had
arrived. A first design, one chain per cell, failed on development fires (it marked nearly everything burned).

**40 test fires, seeds 1000-1039, frozen code** (`evidence/STATE/test.json`; chance 0.5 or more):

| | Burning IoU / precision / recall | Affected IoU / precision / recall | Affected area error | 60 min skill, distance model |
|---|---|---|---|---|
| v3 (current) | 0.155 / 0.468 / 0.188 | 0.459 / 0.975 / 0.466 | 0.520 | 0.035 |
| v4 | 0.262 / 0.437 / 0.401 | 0.738 / 0.872 / 0.832 | 0.123 | 0.033 |

All four declared criteria passed: burning IoU gain 0.108 (95% 0.083 to 0.132), affected IoU gain 0.279 (0.224 to 0.336),
smaller area error, and 60-minute skill not lower by more than the 0.01 margin (-0.002, -0.006 to 0.002). The gain holds
with spot fires, clustered false alarms and weak sensors. With good sensors the 60-minute skill is slightly lower
(-0.007), and at 30 minutes it is slightly lower overall (-0.003).

**Front velocity** (`fire_state.carry`, 40 new fires, seeds 2000-2039, `evidence/STATE/front.json`): Brier skill 0.070
against 0.018 for the distance model at 30 minutes, and 0.122 against 0.034 at 60. Both gains have 95% ranges above 0. It
still expects only 64% of the true new area.

**Real inputs, no truth** (`evidence/STATE/sensors.json`, CAL01 packets, not gated): the state built without one sensor
foretells its hot readings better with v4 for all four sensors (burning AUC 0.65 to 0.70, v3 0.58 to 0.63).

**Weaknesses.** One front from the ignition is assumed: spot fires are missed and barriers do not stop the estimate.
The simulator's fronts are smooth, which favours this method and front velocity. The designer had seen CAL01 scores.
v4 expects more area than v3 but is less precise. It rounds off irregular edges.

**Demo, offline:** `PYTHONPATH=. python tools/state_demo.py`, then open `datasets/processed/state/demo.html`. It also writes
unscored experimental forecasts for the 15 organiser checkpoints (at most 0.15 s each).

### Robustness, after freezing (`evidence/STATE/robust.json`, 12 simulated fires a case, nothing changed afterwards)

| Case | Burning IoU v3 / v4 | Affected IoU v3 / v4 | 60 min skill: distance / front velocity |
|---|---|---|---|
| Typical | 0.211 / 0.332 | 0.589 / 0.798 | 0.037 / 0.191 |
| Irregular fuel and front | 0.123 / 0.131 | 0.436 / 0.630 | 0.022 / 0.050 |
| Barrier with a gap | 0.136 / 0.274 | 0.436 / 0.753 | 0.038 / 0.148 |
| Spot fire | 0.179 / 0.310 | 0.568 / 0.779 | 0.035 / 0.163 |
| Sudden wind reversal | 0.219 / 0.323 | 0.591 / 0.788 | 0.038 / 0.153 |
| One sensor only | 0.016 / 0.096 | 0.115 / 0.500 | 0.025 / 0.075 |
| All sensors silent 2 h | 0.147 / 0.274 | 0.448 / 0.760 | 0.035 / 0.156 |

With irregular fronts v4 is barely better at burning cells and front velocity loses most of its lead. With one sensor the
state is poor under both. A spot fire is small beside the main fire, so pooled figures hide that v4 cannot find it.

### Comparison mode and saved predictions

`http://127.0.0.1:8000/state.html` (linked from research mode, not from the demo) shows v3 and v4 side by side, on six
simulated fires with their truth, and on the organisers' scenarios, without truth, when the package is present.

`tools/verify_predictions.py` checked five organiser-format files (four v3 candidates and v4): 61,440 rows each, all 15
checkpoints, every cell id in order, chances within 0-1, none on unburnable cells, 30 minutes never above 60, recorded
hashes matched (`evidence/STATE/predictions_check.json`). They are kept in `dist/fireline-predictions-ed4ded8.tar.gz`, outside git.
No organiser output format is known: the columns follow `calibration_truth.csv`. v4's file is experimental and unscored.

## Start it

    pip install -r requirements.txt          # Python 3.12, once
    python -m fireline.server                # demo http://127.0.0.1:8000, research mode /research.html, comparison /state.html

Offline. For the comparison on organiser inputs, put their zip in the folder first.

## Tests

| Check (final code, 22 Dec 00:38) | Result |
|---|---|
| Full app suite, fresh copy of the commit with the research ignition model, network refused | 245 passed, 0 failed, 3 skipped (research tests that need `rasterio`) |
| Research tests, in the repository | 20 passed |
| `tools/check_demo.py` on that copy, network refused | exit 0: demo, approval, results, research replay, fallback, abstention, imported map, experimental comparison; no outside connection |

Package: `sh tools/package.sh` writes `dist/fireline-<commit>.tar.gz` (about 75 MB) with everything committed and the
research ignition model, and never replaces an earlier package. The organisers' files are not in it. It needs Python 3.12
and `requirements.txt` installed once.

## Limits

1. IoU 0.14 means most of a forecast map does not match what burned. It is not a tactical perimeter.
2. V0 calls spread in three quiet cases out of four, and only 9 of 221 quiet cases are verified as quiet.
3. New growth under 20 ha is over-predicted about 7 times. Probabilities above 35% run too high.
4. Inputs are maps made after the fire and reanalysis weather, both treated as if they arrived on time.
5. Development years and fires have been used repeatedly. No untouched test of any model here has been run.
6. The saved forecaster is fitted on all development fires: its replays on those fires show behaviour, not accuracy.

## Waiting for you

1. v4 state and front velocity passed on simulations only. To qualify them: fires with real truth never scored.
2. From the organisers: task statement and output format; may `historical_transitions.csv` be fitted on; how long a cell
   burns; what the crew resources mean.
3. Send `requests/data_request.md` (add your name and contact).
4. Decide whether the product should use the leak-free ignition model.
5. The sealed Portuguese fires need no decision: no candidate has qualified.

## Reproduce (repository root, offline once the data is built)

    PYTHONPATH=. datasets/raw/.venv/bin/python tools/p4.py run               # P4, about 13 min
    PYTHONPATH=. python tools/p5.py                                          # P5, about 5 min, app environment with pandas
    PYTHONPATH=. datasets/raw/.venv/bin/python tools/forecaster.py evaluate  # P6, about 17 min
    PYTHONPATH=. datasets/raw/.venv/bin/python tools/demo_forecast.py        # docs/tracks/demo/forecast_demo.html
    PYTHONPATH=. python tools/p9.py                                          # P9, app environment
    PYTHONPATH=. python tools/ps1.py                                         # organiser forecasts
    PYTHONPATH=. python tools/ps1_gate.py                                    # state estimate gate
    PYTHONPATH=. datasets/raw/.venv/bin/python tools/v0lite.py               # V0-lite gate

`datasets/` is not in git. It is rebuilt by `tools/build_progressions.py` and `tools/benchmark.py cache F`
(`PROTOCOL_P3.md`); the P3 step files it loads come from `tools/benchmark.py run F`, which takes hours.

## v5 programme status (22 Dec 2026; simulated results unless stated)
- Frozen release `fireline-frozen` (c91f303) and v4 are unchanged. v5 (`tools/arrival.py`), v5.1 (`arrival51.py`) and v5.2 (`arrival52.py`) are experimental research code; none is qualified, none is integrated or the default.
- v5.2 (evidence first, then the model): on 60 fresh simulated fires, affected-area IoU 0.544 against v4 0.242, v5.1 0.383 and a hot-union baseline 0.394; spot recall 0.31; it fails the barrier false-alarm gate (0.102 against 0.040) and the 20 s one-process gate (36.7 s). Details: `docs/v5/V52_RESULTS.md`.
- What limits accuracy (simulated): sensor noise about 0.09 of IoU, sensor coverage about 0.13, model false alarms the rest; complete clean data gives 0.78, not 0.9. Real data: none pairs sensor readings with 30/60-minute progression for enough incidents (44 observed 60-minute cases from 30 fires; 50 incidents needed), so nothing was trained (`docs/v5/PHASE1_AUDIT.md`, `docs/v5/CENSORING.md`).
- No real forecasting improvement is claimed. 90% is not reached.
- **v5.3** (single bounded run, barrier-respecting evidence expansion; `docs/v5/V53_RESULTS.md`): 40 fresh simulated fires, affected IoU 0.532 against v4 0.283, v5.1 0.438, v5.2 0.558, hot-union 0.407; time 18 s serial (v5.2 37 s), barrier excess and global false alarms below v5.2. Not qualified: affected IoU against v5.2 is below the 0.03 allowance (lower end -0.038), and original gate 5 fails (0.062 against 0.040). Not integrated.
- 30/60-minute forecasts did not improve materially (AP 0.148 against 0.140). On development simulations the same front-velocity head scores AP 0.49 from the true state and 0.14 from the estimate: the limit is front localisation (sensor coverage and revisit time), not the physics or speed model. Coverage 5%/10%/25%/50% of cells gives IoU 0.37/0.54/0.70/0.79; noise 0 to 0.2 changes it by 0.01. All simulated.
