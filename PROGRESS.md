# Progress

Update after every task, not only after every module. Keep it under 120 lines.

## Now

- **Current module:** 7 - Prove it and make it useful
- **Last finished task:** all Module 7 tasks
- **Next step:** owner items in `docs/tracks/REPORT.md`; the versioned demo fixture is in place. Module 6 still needs a teammate to run the demo
- **Tests:** 209 passed, 1 failed (`test_demo`: saved fixture cannot be reproduced, see the tracker)
- **How to run:** `uv venv .venv && uv pip install -r requirements.txt`, then `.venv/bin/python -m fireline.server` and open http://127.0.0.1:8000. Tests: `.venv/bin/pytest -q`

## Modules

| # | Module | Status | Result |
|---|---|---|---|
| 1 | Fire world | Done | All checks pass; 3,500 fires in 0.07 s (maps), 0.79 s (20 m/s storm) |
| 2 | Crews and fair testing | Done | All checks pass; nearest 33.8 ha vs none 57.1 ha on dev fires |
| 3 | Planner | Done | Gate: PASSED. 12.4 vs 16.0 ha, worst tenth 38.7 vs 58.4 ha |
| 4 | Demo screen | Done | All checks pass; new plan about 0.8 s after a wind change (limit 3 s); full run with no network |
| 5 | Data and AI | Done | Gate (self-correction): FAILED, dropped. Ignition model: 0.0492 vs 0.0422 for a simple one on real held-out fires |
| 6 | Win the room | In progress | All tasks done; waits for the teammate check |
| 7 | Prove it and make it useful | Done | Choosing helps clearly only with 3 crews. Real fires: simulator far too slow. Waiting cost passed |

Status is one of: Not started, In progress, Done, Cut.
Tick individual tasks in `PLAN.md`.

## Results

Only numbers from saved runs. Give the file in `runs/`.

| Date | Module | Test | Seeds | Result | File |
|---|---|---|---|---|---|
| 2026-12-19 | 1 | 3,500 six-hour fires, gate < 2 s | maps 0-34, fires 0-99 | 0.07 s; storm 0.79 s | runs/module1_tests.txt |
| 2026-12-19 | 1 | Unfought fire size, 12 h | maps 0-99, fires 0-34 | mean 38 ha, median 12 ha; 40% stay at 5 ha or less | runs/module1_fire_sizes.txt |
| 2026-12-19 | 2 | none vs nearest, mean burned (worst tenth) | dev 0-99: 69 compared, 31 died early | none 57.1 ha (201.3), nearest 33.8 ha (156.0); 55 wins, 0 losses, 14 ties; contained 18 vs 58 | runs/dev_baseline.csv, .json |
| 2026-12-19 | 2 | nearest with safety margin 0 / 5 / 10 / 20 / 30 min | dev 0-99 (69 fires) | mean 29.3 / 31.5 / 33.8 / 36.2 / 38.4 ha; crews caught 14 / 0 / 0 / 0 / 0 | runs/safety_margin.jsonl |
| 2026-12-19 | 3 | GATE, 6 crews: planner vs nearest | 1000-1099, 65 compared | mean 12.42 vs 16.03 ha (gain 95% range 1.51 to 6.6); worst tenth 38.71 vs 58.43; 29 wins, 11 losses, 25 ties | runs/gate_6_crews.csv, .json |
| 2026-12-19 | 3 | 3 crews: planner vs nearest | 1000-1099, 65 compared | mean 16.57 vs 28.14 ha (gain 95% range 6.22 to 17.91); worst tenth 57.43 vs 117.57; 38 wins, 8 losses, 19 ties | runs/test_3_crews.csv, .json |
| 2026-12-19 | 3 | 6 crews, half speed: planner vs nearest | 1000-1099, 65 compared | mean 29.03 vs 39.97 ha (gain 95% range 6.48 to 16.02); worst tenth 114.29 vs 150.29; 37 wins, 11 losses, 17 ties | runs/test_half_speed.csv, .json |
| 2026-12-19 | 3 | 6 crews, double speed: planner vs nearest | 1000-1099, 65 compared | mean 8.17 vs 8.75 ha (gain 95% range 0.25 to 0.97); worst tenth 22.71 vs 25.14; 17 wins, 5 losses, 43 ties | runs/test_double_speed.csv, .json |
| 2026-12-19 | 4 | New plan on screen after a wind change | dev maps 21, 72, 8 | 0.80 to 0.83 s in the browser, 0.75 to 1.02 s at the server | runs/module4_browser.txt, module4_timing.txt |
| 2026-12-19 | 4 | Whole run with no network | dev map 21 | played to 12 h in a container without network | runs/module4_offline.txt |
| 2026-12-20 | 5 | Ignition model on synthetic fires | synthetic years | WITHDRAWN: 0.0047 vs 0.0027 was noise. Without map 29 in training it lost, 0.0020 vs 0.0042 | none |
| 2026-12-20 | 5 | Ignition model on real detections, average precision | 2024-2025, 386 fires | 0.0492 (0.0341 to 0.0693); simple model 0.0422; guessing 0.0196; gain over simple 0.0012 to 0.0128 | runs/ignition_model.json |
| 2026-12-20 | 5 | Same, fires in the riskiest 5% of places and days | same | 19%; simple model 15%. Per million cells a day: predicted 1.52, detected 2.29 | same |
| 2026-12-20 | 5 | Self-correcting planner vs planner, hidden fuel speeds 0.5x to 2x | dev 0-99, 69 compared | 18.9 vs 19.7 ha, gain 95% range -1.38 to 4.07; 10 wins, 11 losses | runs/dev_learning.csv, .json |
| 2026-12-20 | 5 | Crews caught by fire in those worlds | same | planner 33, self-correcting 30, nearest 50 | runs/dev_learning.json |
| 2026-12-20 | 5 | LOSS on the Ooty map, 6 crews: planner vs nearest | 0-99, 80 compared | 5.56 vs 5.36 ha (gain 95% range -0.41 to -0.01); 8 wins, 14 losses, 58 ties; both contained all 80 | runs/ooty.csv, .json |
| 2026-12-20 | 5 | Ooty again, other fires: planner vs nearest | 100-199, 82 compared | 5.67 vs 5.68 ha, a tie. Both Ooty runs together: gain -0.09 (95% range -0.22 to 0.04) | runs/ooty_harder.json |
| 2026-12-20 | 5 | Ooty, 3 crews; windiest day (5.5 m/s); both | same fires | 7.38 vs 7.82 (0.09 to 0.84); 5.60 vs 6.22 (0.17 to 1.2); 6.80 vs 7.46 ha (-0.06 to 1.5, not clear) | runs/ooty_harder.json |
| 2026-12-20 | 5 | More cautious planner (leave direct attack only for a clear gain), 3 versions | dev 0-99, 69 compared | WORSE: 17.0 to 17.8 vs 15.0 ha now. Dropped | runs/dev_cautious_planner.json |
| 2026-12-20 | 5 | Map packages of Cell2Fire (outside project, real forests), settings only | 4, then 3 unseen | first try: fire start silently wrong in 2 of 4. Fixed, then 3 of 3 right | not in git, see Decisions |
| 2026-12-20 | 5 | Five blind messy packages | script, hidden random choices | 5 of 5 match their answers at the first try | tests/test_messy.py |
| 2026-12-20 | 6 | Demo fire 29, chosen to show the difference | dev 29, own wind and 64 wind changes | 43 vs 100 ha; less in 59, same 2, more 3; median 22 ha saved | runs/demo_fire.json |
| 2026-12-21 | 6 | Demo fire 29, versioned fixture (owner approved) | dev 29, own wind and 64 wind changes, two runs identical | 39 vs 100 ha; less in 59, same 1, more 4; median 24 ha saved | runs/demo_fire_v2.json |
| 2026-12-20 | 6 | Clean machine: fresh clone, install, then demo and tests with no network | container, Python 3.12 | demo works, 161 tests pass. First try: 2 tests failed without git, fixed | runs/clean_machine.txt |
| 2026-12-20 | 6 | Our ignition model vs the UI branch's regional model, same fires | 2024-2025, 319 fires both can score | average precision 0.0494 vs 0.0172 (guessing 0.0184); riskiest 5% holds 22% vs 3%. Kept ours | runs/model_comparison.json |
| 2026-12-20 | 7 | RULE NOT MET, 6 crews: Fireline vs always fall back vs always attack | 1000-1099, 65 compared | 12.42 vs 12.71 vs 15.98 ha. Gain over always fall back 0.29 (-0.37 to 0.86) | runs/test_choice_6.csv, test_choice.txt |
| 2026-12-20 | 7 | Same, 3 crews | same | 16.57 vs 18.18 vs 25.34 ha. Gain over always fall back 1.62 (0.22 to 3.25) | runs/test_choice_3.csv |
| 2026-12-20 | 7 | Same on development fires, 6 and 3 crews | 0-99, 69 compared | gain over always fall back 0.71 (-0.12 to 1.59) and 0.55 (-0.81 to 1.93) | runs/dev_choice_6.csv, dev_choice_3.csv |
| 2026-12-20 | 7 | REAL FIRES FAILED, untuned: Monchique 2018, Vila Real 2022 | 200 simulated fires each | 26 ha against 208 real; 23 against 642. Overlap 0.11 and 0.01. Real fronts 8 and 12 m/min, ours 2.4 and 1.1 | runs/real_fires.json |
| 2026-12-20 | 7 | Same fires, blind, branch `physics` 4428d65 (not merged), old speeds / dry-day speeds | 200 fires each | Monchique (3.6% moisture): 27 / 216 ha against 208, right size with dry but range 26 to 410, overlap 0.19 below the circle's 0.36. Vila Real (15.6%, outside the dry set's limit): 23 / 34 against 642, both fail | runs/real_fires_physics.json |
| 2026-12-20 | 7 | Cost of waiting 60 min, forecast vs played | 0-99, 69 fires | PASSED: 6.4 vs 6.0 ha (4.2 to 8.1), rank correlation 0.58 | runs/dev_waiting.json |
| 2026-12-20 | 7 | FAILED and dropped: attack deadline; fewer crews; crews in reserve | same | deadline -0.31 to 14.25 ha; fewer +3.1 ha; reserve 18% of hours saved, +1.2 ha (-0.1 to 2.8) | runs/dev_advice.json, dev_reserve.json |
| 2026-12-20 | 7 | Nilgiris risk model (branch `ml`) vs old recipe, same table | 2024-2025, 244 fresh fires | average precision 0.097 vs 0.048 (gain 0.024 to 0.081); riskiest 5% holds 37% vs 21%; AUC 0.833 vs 0.718. Recomputed from the saved model: same | runs/ignition_region.json |
| 2026-12-20 | 7 | Real fires for tuning, 2015-2021 (7.6): mean average precision / ROC AUC / overlap; distance-only guess 0.273 / 0.866 / 0.178 | 57 fires, 200 each | present engine 0.193 / 0.606 / 0.038, median area 0.06 of real; `physics` old speeds 0.212 / 0.623 / 0.039; `physics` dry-day speeds 0.436 / 0.893 / 0.144, area 0.83, gain over the guess 0.16 (0.12 to 0.21), 44 of 57 better. Overlap still below the guess | runs/real_tune_*.json |
| 2026-12-20 | 7 | Damp fuel fix on dry-day speeds, years left out (7.6). Try 1 FAILED. Try 2 FAILED one check of four: average precision -0.019 (-0.040 to 0.000), limit -0.03 | 57 tuning fires | size error factor 3.2 to 1.8 (damp fires 5.6 to 1.5); within half to double 21 to 30; overlap 0.144 to 0.217 (circle 0.178). Hourly moisture adds almost nothing | runs/real_tune_damp_1.json, _2.json |
| 2026-12-20 | 7 | FINAL REAL-FIRE TEST FAILED on size: `physics` 955dfb4, dry speeds with damp fix (which missed one tuning check) | 48 fires of 2022-2024, opened once | average precision 0.414 vs distance guess 0.227 (gain 0.12 to 0.25), ROC AUC 0.934 vs 0.915, overlap 0.212 vs circle 0.155; median area 2.33 of real, limit 2. Present app engine, reference: 0.211, 0.647, 0.042, area 0.10 | runs/real_final.json, real_final_reference.json |

## Test seed log

Every use of seeds 1000 and above, with the reason.

| Date | Seeds | Config commit | Reason |
|---|---|---|---|
| 2026-12-19 | 1000-1099 | 7a27caa | Module 3 gate, 6 crews. One run. |
| 2026-12-19 | 1000-1099 | 7a27caa | Planned repeats, same frozen config: 3 crews; 6 crews at half and double speed |
| 2026-12-20 | 1000-1099 | c29a0c1 + report script | 7.1, rule written before: fixed tactics, 6 and 3 crews. One run each, planner rows identical to the gate |

## Decisions

- Own fire engine. PROPAGATOR is only an outside check.
- Planner holds the current wind steady. An early 33-fire trial found no gain from planning over many winds.
- Wind and fuel are read when the source cell ignites, as in the plan. A later wind shift does not alter a crossing
  already under way, and burn time does not limit spread.
- "Contained" means no cell could still ignite, judged from what is visible. `run.contained: actual` uses the real
  fire instead. With `possible`, a slow crossing that will fail still counts as open, so times are late.
- Each seed sets both the map and the fire. Early deaths are judged on the `none` run and dropped for every policy.
- Orders name one cell, given every 10 min, so a crew that finishes mid-step waits. Same for every tactic.
- Safety margin stays at 10 min: no crew caught, closest call 7.6 min. 5 min saves about 2 ha but the closest call is
  3.4 min. At 2 min or less crews get caught. Slope slowdown (2.0) is still an unchecked guess.
- Overrun counter fixed: it only looked at step boundaries and missed crews caught mid-step (1 reported, 14 real, at
  margin 0). The dev baseline was rechecked and its rows did not change.
- Planner scores lines with quick forecasts, then plays the best 8 and direct attack with a fast crew model. That model
  is about 11% optimistic on area against the real world, for every choice alike.
- Dev tuning: 3 single changes, all within 0.3 ha. Took late_quantile 0.25 for the best worst tenth. Config frozen.
- The gate average leans on a few big fires: one of the 65 gave 78 of the 235 ha saved. Say so if asked.
- Self-correction dropped by the rule set before the run (95% range had to be above zero). Code is in commit fb3a2d0.
- Crew safety relies on believed fuel speeds. When fuels burn faster than believed, crews do get caught.
- The ignition model learns from VIIRS detections 2012-2021, is sized and calibrated on 2022-2023 and scored on 2024-2025.
- 2024-2025 read a fourth time, 2026-12-20, one run, for the model with fire history; model and rules committed first, no tuning
  after. Read once more only to recompute that saved score at the merge.
  The score was read twice (a calibration bug, ranking unchanged), and the years once more to compare models. No tuning on them.
- Importer checked against 13 plausible file shapes: 12 were refused, among them other cell sizes, which 5.1 had claimed.
  All are read now. Decimal commas with three digits were read as thousands, fixed.

## Blockers

- 5.3 was not done by a teammate: the same author wrote the importer and the file maker, so only the choices were hidden.
  So real outside files were tried too (github.com/cell2fire/Cell2Fire, data/*/Fire1, Fire2, Harvest40x40; not copied here).
  Organisers' own format is still unknown. Excel and NetCDF files must be saved as CSV, GeoTIFF or NPZ first.
- Ooty map: real ground, invented fire and crews, placed by rules fixed before any run. Wind there is 2 m/s, from a 25 km weather
  model cell, so fires stay small and simple dispatch is enough. Not tuned afterwards.
- Waiting on organisers: definition of "contained"; whether open-source libraries and AI coding tools are allowed;
  data column names.

## Session log

- 2026-12-20: Modules 1 to 7.5 done, `ml` and UI merged, 7.6 final real-fire test run and failed on size. Next: user decides on `physics`.
