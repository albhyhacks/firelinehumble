# Fireline: baseline versus final, 21 December 2026

Research results only. **Nothing here is ready for operational use**, and nothing has been tested on an Indian fire.
"Baseline" is what existed when the five-hour window began (about 21:00 IST); "final" is what exists now.

## Summary

- **Spread forecasting accuracy did not improve.** V0 is still the best candidate on Portuguese fires. P4 failed.
- **On the organisers' data forecast accuracy is unknown**: predictions are frozen and unscored.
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

**No accuracy on the organisers' data is claimed.** Nothing has been scored there under the current method, and no
organiser model or score is available to compare with.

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

## Tests

| Check (code of commit b2a174a) | Result |
|---|---|
| Full app suite, run inside a fresh extraction of the package | 232 passed, 0 failed, 3 skipped (research tests that need `rasterio`) |
| Research tests, in the repository | 20 passed |
| `tools/check_demo.py` from the package, network blocked | demo, approval, results, research replay, fallback, abstention, imported map: all passed |
| `tools/ps1.py` from the package | to be repeated for the sprint package |
| P6 and P5 reruns (at P8) | identical, apart from the last digit of one figure |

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

1. **Approval to score the frozen predictions** on CAL01.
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
