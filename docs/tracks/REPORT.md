# Fireline: baseline versus final, 21 December 2026

Research results only. **Nothing here is ready for operational use**, and nothing has been tested on an Indian fire.
"Baseline" is what existed when the five-hour window began (about 21:00 IST); "final" is what exists now.

## Summary

- **Spread forecasting accuracy did not improve.** V0 is still the best candidate. P4 failed 6 of its 8 gates.
- **Ignition accuracy did not improve.** A data leak was removed at no measurable cost.
- **New and working:** a research forecaster that takes timestamped updates, falls back or abstains, and runs offline.
- **Uncertainty ranges are not reliable** forward in time, and are printed as such.
- The product (engine, planner, server, shipped ignition model) behaves as before. The sealed fires were not scored.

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

## Tests

| Check | Result |
|---|---|
| App test suite | 218 passed, **1 failed** (`test_demo`, known), 3 skipped (research tests that need `rasterio`) |
| Research tests (progression, ingest, P4, forecaster) | 20 passed |
| Product server script, network blocked | scenario, wind change, plan approval and results all passed |
| P6 rerun, network blocked | results and model file byte-identical |
| P5 rerun, network blocked | same numbers; one calibration figure differs in the 16th digit |
| Demo rebuilt, network blocked | same forecasts; only the printed timings differ. No scripts or outside links |

## Limits

1. IoU 0.14 means most of a forecast map does not match what burned. It is not a tactical perimeter.
2. V0 calls spread in three quiet cases out of four, and only 9 of 221 quiet cases are verified as quiet.
3. New growth under 20 ha is over-predicted about 7 times. Probabilities above 35% run too high.
4. Inputs are maps made after the fire and reanalysis weather, both treated as if they arrived on time.
5. Development years and fires have been used repeatedly. No untouched test of any model here has been run.
6. The saved forecaster is fitted on all development fires: its replays on those fires show behaviour, not accuracy.

## Waiting for you

1. Send `requests/data_request.md` (add your name and contact).
2. Decide whether the product should use the leak-free ignition model.
3. Approve a new demo fixture: `tests/test_demo.py` still fails.
4. The sealed fires need no decision: no candidate has qualified.

## Reproduce (repository root, offline once the data is built)

    PYTHONPATH=. datasets/raw/.venv/bin/python tools/p4.py run               # P4, about 13 min
    PYTHONPATH=. python tools/p5.py                                          # P5, about 5 min, app environment with pandas
    PYTHONPATH=. datasets/raw/.venv/bin/python tools/forecaster.py evaluate  # P6, about 17 min
    PYTHONPATH=. datasets/raw/.venv/bin/python tools/demo_forecast.py        # docs/tracks/demo/forecast_demo.html

`datasets/` is not in git. It is rebuilt by `tools/build_progressions.py` and `tools/benchmark.py cache F`
(`PROTOCOL_P3.md`); the P3 step files it loads come from `tools/benchmark.py run F`, which takes hours.
