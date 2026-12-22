# Fireline three-track tracker

This is the one status file for the work after `Fireline_Claude_Handover.md` (21 Dec 2026). The handover and the three earlier
sprint folders stay as the historical record. Research and simulation only. Not for firefighting or evacuation decisions.

Status words: **PASS**, **FAIL**, **NO-GO** (ran, did not meet its rule), **BLOCKED** (needs something we do not have),
**NOT STARTED**, **TODO**.

Criteria and budgets below were written on 21 Dec 2026 before any experiment of this sprint. They are not edited afterwards.
Results go in the status board and the log.

## Programme 2 (21 Dec 2026): validated forecasting

The owner asked for a full audit, open research data, benchmarked alternatives and qualification, still research only.
This supersedes the earlier "no ML before a qualified physical baseline" for **benchmarking**; adoption in the product stays gated.
Issues: `ISSUES.md`. Current rules: `PROTOCOL_P3.md` (`PROTOCOL.md` is P2, history). Sealed fires: `holdout.json`, **not scored**.

| ID | Module | Depends | Done when | Status |
|---|---|---|---|---|
| A5 | Audit and issue register | none | code, data and models read; findings reproducible | **done** for engine, evaluator, data builders, ignition code |
| A6 | Full progression dataset | A5 | checksummed source, all mapped times, unknown mask, manifest | **done**: 145 fires; weather at the first map (I16) |
| A7 | Benchmarks G and F with baselines (P3) | A6, protocol | all models scored on the same purged folds | **done** |
| A8 | Candidate and sealed holdout | A7 GO, owner | one sealed scoring of a committed candidate | **NOT REACHED: P3 is NO-GO** |
| A9 | Outside-region test (US airborne perimeters) | A8 | frozen candidate scored once | gate |
| B5 | Observation updating: skill against forecast age | A7 | newer map beats older map on held-out fires | partly: skill by horizon reported |
| B6 | Forecast intervals on V0 | P3 | declared coverage test | **measured** in P6: not reliable forward in time |
| B7 | Archived forecast weather in place of reanalysis | A7 | skill loss measured on fires from 2022 | TODO; GFS, GEFS, ECMWF open data and Open-Meteo previous runs answer |
| B8 | Ignition model with knowable-time weather (I08) | B1 | same rule as its first test | **done** in P5: rebuilt from the saved table, no download |
| C5 | Compile cache keyed on engine source (I11) | C3 | stale-cache test cannot reproduce | **done** |
| C6 | Versioned ingestion: source, observed, available, resolution, quality; staleness and outage tests | A6 | failure injection tests pass | **core done** (`fireline/ingest.py`); not connected to any feed |
| C7 | Integration, stress and latency on the chosen model | A8, C6 | p95 and memory reported | gate; model latency measured |

## P12, 21 Dec 2026: fixture, regression, package

`runs/demo_fire_v2.json` versioned (43 ha file unchanged). 232 passed, 0 failed, 3 skipped inside a fresh extraction of the
package; 20 research tests passed. `tools/package.sh`. Details in `REPORT.md`.

## Organiser data (PS1, wind shift), 21 Dec 2026: ingested; spread forecasts are not usable

`PS1_THE_BLACKOUT_Wind_Shift_Datasets.zip` appeared in the repository at 22:31. Method declared first
(`PROTOCOL_PS1.md`), code `tools/ps1.py`, evidence `evidence/PS1/`. The files are not committed. No task statement came with
them, so the output format is assumed to be that of `calibration_truth.csv`.

| CAL01, five checkpoints, one left out in turn | Result |
|---|---|
| Affected so far | average precision 0.93, overlap 0.74 |
| Burning now | average precision 0.12: poor |
| New in 6 steps, declared method | **worse than no spread**: 10,284 cells expected, 1,693 true |
| New in 6 steps, recalibrated after seeing that | totals right (1,822), skill 0.07 over nothing, no cell reaches 50% |

Predictions for CAL01, BLIND01 and BLIND02 (61,440 rows): `datasets/processed/ps1/predictions.csv`, not in git. BLIND has no
truth here and is unscored. Research mode loads the organisers' ground as "Imported map: ps1"; `--app` adds it to the
simulator too (the server test expects two maps there, so it is not the default). Crew resources are not used.

## P10 and P11, 21 Dec 2026: experimental research mode in the app

- `web/research.html` and `/api/research/*` (`fireline/research.py`): V0 from timestamped records, distance-only fallback,
  abstention, user weather form, replay of three packaged development fires, any imported map. Command line:
  `python -m fireline.research`. The default engine, planner and session are untouched (tested).
- Offline end to end (network blocked): `tools/check_demo.py` covers the old demo and the research mode.
- Outsider data: the five messy packages in `tests/messy/` go from import to forecast. The organisers' package arrived later: see above.
- A user map is outside the training region: accuracy there is unknown, and every answer says so.

## P9 result, 21 Dec 2026: ignition leakage audit and serving inputs

Protocol `PROTOCOL_P9.md`, evidence `evidence/P9/`. No 2024-2025 scoring.

| Model, day-before weather | AP 2017-23 | AP 2022-23 (all layers in the past) |
|---|---|---|
| A0, all features (served) | 0.108 | 0.131 |
| A1, no land cover, greenness or roads | 0.086 | 0.090 |
| History only | 0.053 | 0.053 |
| Old simple model | 0.040 | 0.048 |

A1 qualified but lost more than the allowed 0.01 to A0, so A0 is served (`data/ignition_research.joblib`), with inputs
`data/ooty_fire_asof.npz` carrying 30 March weather for 31 March (rebuilt for all 4096 cells). Its static layers are free of
future information only from 2022. Also found: I35, I37. Shipped model and inputs unchanged.

## P8, 21 Dec 2026: final report

`REPORT.md`: baseline against final, test results, limits, what waits for the owner. No experiment after P6.

## P6 and P7 results, 21 Dec 2026: working research forecaster; its ranges are not reliable

Protocol `PROTOCOL_P6.md`, committed before the run. Code `tools/forecaster.py`, evidence `evidence/P6/`.

- Tiers: V0, else distance only (no weather needed), else abstain. A model file that fails its checksum is not loaded.
- Checks passed: all 571 cases replayed from the log match the benchmark exactly (difference 0.0); late records change
  nothing; tiers trigger as declared. One forecast: median 0.18 s, p95 0.89 s.
- Uncertainty **failed** its gate: the 80% range covers 79% cross-fold but 69% forward in time. Printed as "not reliable".

| Inputs (replay, development fires) | Cases | IoU | Brier skill | Current inputs, same cases |
|---|---|---|---|---|
| Current | 571 | 0.144 | 0.148 | |
| Weather 6 h old | 571 | 0.137 | 0.041 | 0.144 / 0.148 |
| Weather 24 h old | 571 | 0.132 | -0.043 | 0.144 / 0.148 |
| Perimeter one map old | 510 | 0.100 | 0.077 | 0.149 / 0.155 |
| Distance only (no weather) | 571 | 0.100 | 0.022 | 0.144 / 0.148 |

Fresh inputs matter: an old perimeter costs a third of the overlap, old weather most of the probability skill.

P7: two crash bugs in the forecaster fixed with a test (I33). Product server script passed (scenario, wind change, plan
approval, results). The product engine and product ignition model are unchanged: nothing passed a gate that would
replace them.

## P5 result, 21 Dec 2026: leakage removed, no accuracy gain

Protocol `PROTOCOL_P5.md`, committed before the run. Evidence `evidence/P5/`. One run.

| Ignition model, Nilgiris | AP 2017-23 | same-day AUC | AP 2024-25 (second look) |
|---|---|---|---|
| Shipped, detection-day weather (leaky) | 0.113 | 0.762 | 0.097 |
| A0, same forest, day-before weather | 0.108 | 0.766 | 0.090 |
| K1 boosted | 0.095 | 0.774 | not scored |
| K2 forest + boosted | 0.104 | 0.775 | not scored |
| K3 forest + boosted + logistic | 0.107 | 0.776 | not scored |

No candidate passed, so A0 is the leakage-free model. Leaky minus A0: 95% range -0.003 to 0.013 (2017-23) and -0.012 to
0.019 (2024-25), so removing the leak costs no measurable accuracy. It does not improve it either. Calibration is about
the same for both and poor year to year (predicted over detected 0.77 to 1.82 in 2020-23). Without `greenness` A0 gives
0.106. Weather is reanalysis: a live system would need yesterday's observed or analysed weather. The product model is
unchanged; the owner decides on the swap.

## P4 result, 21 Dec 2026: NO-GO

Protocol `PROTOCOL_P4.md`, committed before any model. One run, no rerun, no tuning. Evidence in `evidence/P4/`.
Sealed holdout not scored. Product engine unchanged. Development evidence, archived replay, quiet labels unverified.

Label audit first: of 221 quiet fixed-horizon cases only 9 lie inside a fire's mapped record; 212 are past the last map.
VIIRS contradicts 21 of them (dropped from the primary set), and could not see 112 (no pass).

| Primary set, 74 fires, 550 cases (350 growth) | IoU | Brier skill | Calibration error | Quiet cases with a cell called |
|---|---|---|---|---|
| V0 (research candidate) | 0.144 | 0.146 | 0.0053 | 75% |
| P4 | 0.136 | -0.020 | 0.0075 | 68% |
| P4 without its area step (ablation) | 0.155 | 0.163 | 0.0044 | 77% |
| Wind ellipse | 0.121 | -0.368 | 0.0128 | 97% |
| Frozen engine | 0.123 | -0.319 | 0.0163 | 100% |
| Disc | 0.100 | 0.023 | 0.0041 | 95% |
| Persistence | 0.063 | 0.050 | 0.0021 | 57% |

Gates: passed 4 (expected-area ratio 1.16) and 8 (p95 latency 0.34 s). Failed 1, 2, 3, 5, 6, 7.
P4 minus V0: IoU -0.008 (95% -0.024 to 0.009), Brier skill -0.17 (-0.35 to -0.03). Forward in time P4 is much worse
(skill -0.78, expected area 3.1 times mapped). Its growth classifier (AUC 0.78) ranks growth worse than V0's own expected
area (0.83).

The ablation beat V0 on these cases. That is an observation made after seeing results, on incidents already used: it is
not adopted, and could only be tested on new fires under a new protocol.

Limits of V0, the candidate kept: IoU 0.14 at fixed horizons; calls spread in three quiet cases of four; new growth under
20 ha is over-predicted about 7 times; forward in time it predicts 1.7 times the mapped area; Portugal only; reanalysis
weather and maps made afterwards, not an operational feed; no sealed or Indian test.

Demo: `docs/tracks/demo/forecast_demo.html` (opens offline), remade by `tools/demo_forecast.py`.
Data request for FSI and the Tamil Nadu Forest Department: `requests/data_request.md`, drafted, not sent.

## P3 result, 21 Dec 2026: NO-GO

Evidence: `evidence/P3/` (`results_G.json`, `results_F.json`, `rows_*.json`, `diagnose.txt`, `latency.json`, `tests_idle.log`).
Development fires only, archived replay, Portugal. Chosen model: **V0** boosted trees.

| | F: IoU | F: Brier skill | F: area ratio | G: IoU | G: Brier skill | G: area ratio |
|---|---|---|---|---|---|---|
| Trees V0 (chosen) | 0.144 | 0.148 | 0.99 | 0.225 | 0.215 | 1.39 |
| Trees V3 (calibrated) | 0.152 | 0.177 | 1.69 | 0.224 | 0.215 | 1.64 |
| Wind ellipse | 0.121 | -0.379 | 1.26 | 0.174 | 0.073 | 1.88 |
| Frozen engine | 0.123 | -0.314 | 0.97 | 0.138 | -0.051 | 0.67 |
| Disc | 0.100 | 0.022 | 1.43 | 0.130 | 0.066 | 2.02 |
| Persistence | 0.063 | 0.051 | 1.59 | 0.075 | 0.054 | 1.38 |

F: 75 fires, 571 cases (350 with growth). G: 99 fires, 747 cases.

| GO check | Verdict |
|---|---|
| Brier skill above each simple model, range above 0 (F and G) | pass |
| IoU above each simple model, range above 0, G | pass (smallest: over wind ellipse 0.051, 0.037 to 0.065) |
| IoU above each simple model, range above 0, F | **FAIL**: over wind ellipse 0.023 (-0.000 to 0.048), over engine 0.021 (-0.005 to 0.048) |
| Median expected-area ratio 0.67 to 1.5 | pass (0.99) |
| Both gains above 0 forward in time | **FAIL**: IoU -0.008 against the frozen engine; area ratio 1.75 |
| p95 one forecast under 5 s, idle | pass: 0.27 s at load 1.8 (0.54 s at load 5); data loading not timed |

**Selection.** V3 had the best F Brier skill and its gain over V0 was above 0 (0.029, 0.007 to 0.052), but its G IoU was
lower by 0.001, so the rule kept V0. It would also have failed the area check.

**What holds up.** On growth cases V0 beats every simple model, with a band of latitude left out too (F: all but the engine's
IoU range). **What does not.** Whether a fire keeps growing: in 76% of quiet cases V0 calls at least one cell (median expected
35 ha), though it ranks growth against none with AUC 0.82. With a 30 km buffer the IoU gain over the wind ellipse and engine
is not above 0. Chances above 0.35 are too high (0.80 said, 0.64 happened).

**Read with care.** The large F Brier gain over the wind ellipse comes mostly from 3 of 75 fires (without them the ellipse
scores +0.006, not -0.38).

**Little new growth (I20).** Where 10 ha was mapped (G median) V0 expected 178 ha; even the best threshold picked afterwards
gives IoU 0.14. Nothing known at issue time separates these from larger growth well enough. Early fires are not the weak
case: G IoU 0.25 under 50 ha burned at issue, 0.18 over 500 ha.

**Tests** (idle run after P3): 218 passed, 1 failed (`test_demo`, known), 1 skipped (needs the research environment, where
`test_progression` and `test_ingest` pass, 15).

**Run note.** The P3 run was suspended for 6 h 12 min when the laptop lid closed, and resumed by itself. No stage was repeated.

## Next for programme 2

1. **Owner:** send the data request (`requests/data_request.md`; add your name and contact). Verified quiet periods are what is missing (I29).
2. No further experiments on these development incidents for the stopping problem. A new protocol needs new fires.
3. The sealed fires stay sealed: no candidate has passed its gates, so there is nothing to approve.
4. **Owner:** `tests/test_demo.py` still fails; a new demo fixture needs your approval.

## Status board (programme 1)

| ID | Task | Depends on | Status | Evidence (under `docs/tracks/`) |
|---|---|---|---|---|
| A0 | Reconcile receipts, freeze baseline identity (H0) | none | **PASS**, one hash reconciled | `evidence/A0/`, `evidence/A2/baseline.json` |
| A1 | Validate historical measurements | A0 | **PASS** for archived-input replay only | `evidence/A1/` |
| A2 | Independent evaluator and frozen splits (H1) | A0, A1 | **PASS** | `splits.json`, `evidence/A2/`, `tools/evaluate.py`, `tests/test_evaluate.py` |
| A3 | Calibrate and compare propagation models (H3) | A1, A2 | **NO-GO**, baseline stays | `evidence/A3/` |
| A4 | Unseen geographic regions | A3 GO; fresh data for a real claim | NOT STARTED (gate) | |
| B1 | Audit ignition model leakage | none | **PASS** (audit done), one finding open | `evidence/B1/`, `tests/test_leakage.py` |
| B2 | Dynamic weather and observation updates | A3 GO | NOT STARTED (gate) | |
| B3 | Forecast uncertainty | A3 GO, B2 | NOT STARTED (gate) | |
| B4 | Hybrid ML corrections | A3 GO, A4, B2, B3 | BLOCKED, no qualified physical baseline | |
| C1 | Shared-lock contention | none | **PASS**, fixed | `evidence/C1/` |
| C2 | Replay discrepancy | none | **PASS** as "cause not recoverable"; the failing test stays a release blocker | `evidence/C2/` |
| C3 | Deterministic execution | none | **PASS** after one fix; one hazard caught by test, not prevented | `evidence/C3/`, `tests/test_determinism.py` |
| C4 | Offline integration | C1, C3 | **PASS** | `evidence/C4/`, `evidence/final_tests.log` |
| R | Release and organiser benchmark (H7) | all above, organiser package, fresh fires | BLOCKED | |

## Results by gate

| Module | Claim | Frozen baseline | Candidate | Split / count | Uncertainty | Verdict |
|---|---|---|---|---|---|---|
| A0 | Receipts hold | 13 manifest hashes | 12 reproduced bit for bit | n/a | Ooty score array differs by 1e-19 (thread order); AP and AUC equal to 10 places | PASS |
| A1 | Mapped fires can be replayed | n/a | minutes match 105/105, start inside burned 105/105, none on edge, 0.375% of new cells on non-burnable ground | 105 fires, 80 spatial groups | rasterisation checked on 1 fire only | PASS (replay) |
| A2 | Evaluator reproduces the saved scores | IoU 0.042, AP 0.211, area 0.102 | same within 0.00005 on each fire | 48 fires | | PASS |
| A3 | Scaled dry-day speeds beat the engine | IoU 0.040, AP 0.201, Brier 0.043, area 0.07, p95 9.5 ms | IoU 0.220, AP 0.361, Brier 0.062, area 1.29, p95 121 ms | 105 fires, 5 spatial folds | IoU gain 0.180 (0.156 to 0.203); over fitted disc 0.080 (0.056 to 0.101) | NO-GO |
| B1 | History features do not look ahead | AP 0.113 (same-day weather) | AP 0.108 (day-before weather) | 2017-2023, year by year | difference -0.003 to 0.013 | PASS |
| C1 | A wind change meets 3 s during playback | p95 3.07 s, max 3.79, 2 of 20 over | p95 1.60 s, max 1.68, 0 of 20 over | 20 changes | one machine | PASS |

## Findings

**Track A**
- The dev set is 105 fires, not 48. The 57 fires of 2015-2021 had also been used. The earlier tune/test split was not
  spatially disjoint: 6 map groups held fires from both.
- The frozen engine is far below a disc with one fitted growth rate (IoU 0.040 against 0.141).
- A3 failed two of its checks. **Brier** rose from 0.043 to 0.062, which is also worse than predicting no spread (0.046):
  the candidate finds far more of the burned ground but its chances are overconfident. **Runtime** rose 13 times. That
  limit was badly chosen, since a fire that spreads 18 times as far costs more, but it was the rule. Neither is waived.
- Chosen settings sit at the grid's edge (speed scale 0.25-0.35, chance 1.5-2.0), so the best setting may lie outside it.
- The candidate speeds come from the unmerged physics branch; their origin is not in this checkout, and they were judged
  on the 2015-2021 fires before. On 2022-2024 alone the gain is 0.178 and median area ratio 1.73.
- Every number is a replay with weather fetched after the fact, fires that crews fought, and no unobserved-cell mask.

**Track B**
- Fire-history features use earlier years only, and recent fires stop 4 days before (tests).
- Temperature, humidity, wind, moisture and the rolling rain and dryness windows use the detection day itself, which is
  not known when the day starts. Measured effect on development years is small. The saved model was not retrained.
- Land cover (2021) and greenness (2019-21) are applied to earlier years, and the Ooty screen reuses one day's inputs.
- History carries much of the skill: AP 0.090 without past years, 0.053 with history alone.

**Track C**
- A replanning tick held the lock for up to 2 s, then the wind request planned again. Now the forecasts run on up to 4
  threads (25-35% faster, identical results) and a plan made for replaced wind is abandoned before it changes anything.
  Behaviour differs only when a wind change arrives during a replanning tick.
- Demo replay: at minute 240 direct attack beats the present line by 1.7%, under the 3% needed to switch. The fixture
  switched there. Threads, CPU features, hash seed, compile cache and the fixture's own commit all give 39 ha, not 43.
  Lower thresholds give 46 ha. `runs/demo_fire.json` is unchanged.
- **Stale compiled code:** after an edit to `engine.py` the planner keeps the old physics from numba's cache. A test now
  fails when that happens; delete `fireline/__pycache__` (or the `NUMBA_CACHE_DIR`) after editing the engine.
- The Ooty risk model gave different last bits on every run. Fixed by predicting on one thread.

## Deviations from the written budgets

- A3: runtime was to be taken from the pool runs. The baseline's included compile loading (p95 1.8 s), so both were
  timed warm and serial. Changed, and invariant checks added, before the A3 run.
- C1: a third condition (request at a random moment) was added, because requests sent right after an update never met
  the lock. The probe was run several times while fixing; all runs that carry a number are kept.
- A0: recomputing the two saved score arrays read 2024-2025 once more. Nothing was fitted or chosen from it.

## Next actions

1. **Owner:** decide whether to open a second calibration (A3b). It needs a new rule written first: an absolute runtime
   budget, a calibration step for the burn chance, and a wider speed range. Changing these after seeing A3 is your call.
2. **Owner:** approve a new demo fixture (`python -m fireline.demo`), or leave the test failing.
3. Get fires nobody has looked at, the organiser brief and scoring rule. A4 and release cannot be claimed without them.
4. Ignition model: rebuild with day-before or forecast weather when `data/nilgiris/region/` is made again.

## Acceptance criteria and budgets

### Track A: prediction accuracy

| ID | Acceptance | Budget |
|---|---|---|
| A0 | Every SHA-256 in `docs/intelligence_m0/baseline_manifest.json` matches. Full test suite counted. Saved historical scores reproduced to 0.001 (by A2). | 1 suite run |
| A1 | On all development fires: (a) mapped minutes equal end minus start in the sources file; (b) start mask inside burned mask, neither on the map edge; (c) new burned cells on non-burnable ground at most 2% of all new burned cells; (d) rasterisation rule sensitivity measured wherever source outlines are in the checkout; (e) overlapping fires grouped; (f) every input labelled as known at issue time or retrospective. A retrospective input limits claims to "archived-input replay". | 15 min compute |
| A2 | Fixtures pass: exact match, no overlap, shifted mask, unknown cells, zero growth, unequal horizon, disjoint IDs, transform/CRS mismatch, future input. Code, config, data and split hashes frozen before A3. Per-fire output. Frozen-engine and no-growth comparators plus one physical comparator that never sees the true area. | 1 baseline run, 200 seeds per fire |
| A3 | **GO** only if all hold on held-out folds, with the candidate chosen on the other folds: (1) 95% paired group-bootstrap range of the gain in mean newly-burned IoU over the frozen engine is above 0; (2) mean IoU is above the fitted-disc comparator; (3) median area ratio within 0.5 to 2; (4) mean AP falls by at most 0.02 and mean Brier rises by at most 0.005; (5) p95 runtime at most twice baseline; (6) invariants pass (seeded repeat, non-burnable stays unburned, calm flat symmetry, wind reversal). Otherwise NO-GO, baseline stays. A GO is development evidence only and does not replace the default. | At most 20 candidate settings. 200 seeds. 45 min wall clock. Diagnostics counted apart |
| A4 | Fires from a region never used, scored once with the frozen candidate. Holding out parts of Portugal is development evidence only. | 1 run. Needs new data approved by the owner |

Primary metric: per-fire IoU of newly burned cells at burn chance 0.5 or more, over burnable cells not burning at the start.
Secondary: average precision, Brier, precision, recall, area ratio, |ln area ratio|, runtime p50 and p95.

### Track B: intelligent forecasting

| ID | Acceptance | Budget |
|---|---|---|
| B1 | Each feature traced to when it is knowable. History features shown unchanged when later fires are altered. Same-day weather replaced by previous-day weather and the change in AP measured. History-only, environment-only, full, shuffled-history and no-history compared on folds 2017 to 2023. 2024-2025 not opened. | 6 variants, 7 folds, 30 min |
| B2 | Forecast issued at time t uses nothing later than t (enforced by test). Updated forecast beats stale forecast on later observations on held-out fires. Missing or expired input is flagged, never invented. | to set when A3 is GO |
| B3 | Ensemble size study 24/48/96 with paired seeds. Brier and reliability on held-out fires no worse than baseline, coverage reported. | to set |
| B4 | Predeclared gain over the qualified physical baseline on the same protocol, invariants kept, fallback for unfamiliar inputs. | to set |

### Track C: software reliability

| ID | Acceptance | Budget |
|---|---|---|
| C1 | Lock wait and hold times measured directly, 20 wind changes idle and 20 during playback, p50/p95. A fix only if contention is confirmed, with a regression test and unchanged replay results. The 3 s limit stays. | 2 x 20 repeats |
| C2 | First differing decision traced with candidate scores. Cause shown, or named as not recoverable. `runs/demo_fire.json` not changed without the owner's approval. | 6 replays |
| C3 | Same inputs give the same output hashes across processes, thread counts, hash seeds and cold or warm compile cache. Any way to break this is shown by a test. | 6 replays |
| C4 | Suite and demo server run with no network. No external URL loaded by the page. Exact pass, fail and skip counts. | 1 run |

## Immutable

`config.yaml`, models in `data/`, `data/real_fires/`, everything in `runs/`, the three earlier sprint folders, test assertions.

## Log

Newest last.

- 2026-12-21: Criteria committed (2008cff). Baseline suite 183 passed, 1 failed (demo fixture).
- 2026-12-21: A1, A2, C1, C2, C3, B1, C4 run. A3 declared, then run once: 20 settings, 33 s, NO-GO.
- 2026-12-21: Accuracy sprint. Truth-fitted organiser pipeline quarantined; v2 declared, learning nothing from the
  package. V0-lite declared, run once: gate failed. v3 state estimate declared, truth-free gate passed; predictions
  frozen, unscored. Sealed fires not scored.
- 2026-12-22: CAL01 diagnostic approved and run once. Bottleneck: fire-state estimate. Nothing selected from it.
- 2026-12-22: State v4 and front velocity passed declared criteria on simulated fires; experimental, not integrated.
- 2026-12-22: v4 frozen; robustness cases run once; added as the experimental page /state.html; predictions verified.

## Reproduce (from the repository root, Python with `requirements.txt`)

```sh
PYTHONPATH=. python docs/tracks/evidence/A0/verify.py
python tools/evaluate.py baseline
PYTHONPATH=. python docs/tracks/evidence/A1/validate.py        # add rasterio to the path for the outline check
PYTHONPATH=. python docs/tracks/evidence/A3/calibrate.py run
PYTHONPATH=. python docs/tracks/evidence/B1/audit.py
PYTHONPATH=. python docs/tracks/evidence/C1/lock_probe.py after.json
sh docs/tracks/evidence/C4/run.sh python
python -m pytest -q
```

`evaluate.py baseline` and `calibrate.py run` stop if the evaluator, engine, config or data differ from what was frozen.
