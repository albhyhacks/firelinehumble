# Issue register

Severity: **S1** makes results or decisions wrong, **S2** biases or limits claims, **S3** minor. Opened by the audit of
21 Dec 2026. "Verified" means checked in this repository, not taken from an earlier report.

| ID | Sev | Issue | Evidence | Where | Proposed fix | Closed when | State |
|---|---|---|---|---|---|---|---|
| I01 | S1 | Spread chance is below the self-sustaining level: at cover 0.75 and no wind, 95-100% of shrub, forest, plantation and shola fires go out before 100 ha | verified, `evidence/AUD/engine_checks.txt` | `config.yaml` fuels, `engine.cross` | fit chance and speed to observed intervals | a model passes P2 GO | open: engine Brier skill is below no-growth in P3 (G -0.05, F -0.31); the product still uses it |
| I02 | S2 | Grid bias: wind-driven fire head up to 17 degrees off the wind (22.5 degrees off the grid axes) | verified, same file | `engine._spread` 8 neighbours | 16 neighbours, or a level-set / minimum-travel-time front | head error under 5 degrees at all bearings | open |
| I03 | S2 | Spread speed uses the burning cell's fuel, chance the target's | read | `engine.cross` | decide from P2 fit, not by taste | measured both ways | open |
| I04 | S1 | Each fire was reduced to one window on a 6.4 km map; larger fires and later progress dropped | verified, `tools/get_real_set.py` | data builder | full progression dataset | built | **closed**, `tools/build_progressions.py` |
| I05 | S2 | A3 folds split fires only by map overlap: same-day fires with the same weather landed in different folds | verified | `tools/evaluate.py` | group by date and distance | P2 splits | fixed in P2; A3 numbers keep the caveat |
| I06 | S2 | The 2018 fires used CORINE 2018, which can show their own burn scar | read; CORINE 2018 imagery runs into 2018 | `tools/get_real_set.py` | 2012 layer up to 2018 | P2 data uses it | fixed in P2 only |
| I07 | S2 | Burned at an unknown time was treated as unburned or burned | verified: median 3%, p90 25% of burned cells | data builder | mask | P2 scoring ignores them | fixed in P2 |
| I08 | S2 | Ignition model's weather features use the detection day itself | verified, `evidence/B1/` | `tools/get_nilgiris.py` | day-before or forecast weather | rebuilt and re-scored | **closed** for the research model (P5, `data/ignition_region_asof.joblib`); the product model still uses same-day weather until the owner approves a swap |
| I09 | S2 | Ooty risk screen reuses one day's inputs; land cover 2021 applied to 2012-2020 | verified | `ai_region.predict` | daily inputs, staleness flag | stale input is refused or flagged | open |
| I10 | S2 | No forecast uncertainty or "unfamiliar conditions" refusal anywhere | read | product | interval coverage from held-out errors; input range checks | coverage measured; refusal tested | open |
| I11 | S1 | A numba compile cache can keep old engine code in the planner after an edit | verified, `evidence/C3/stale_cache.txt` | `rollout.py` | key the cache on the engine source hash | test cannot reproduce it | **closed**: cache dropped on engine change, test |
| I12 | S2 | Saved demo cannot be reproduced; one test fails | verified, `evidence/C2/` | `runs/demo_fire.json` | owner approves a new fixture | suite passes | waiting on owner |
| I13 | S2 | No public timestamped fire perimeters for India: nothing about Indian accuracy can be validated | searched 21 Dec 2026 | data | request from FSI / state forest department | data received | **blocked**, owner |
| I14 | S3 | Weather and elevation services used are free for non-commercial use (Open-Meteo); a department deployment needs its own licence or ECMWF/IMD access | provider terms, not yet read in full | data pipeline | read terms, choose source | written decision | open |
| I15 | S3 | Fuel classes and cover fractions are assumed from 25 ha land-cover units, not measured fuel | read | `fuel_of` | compare Portuguese national fuel map | error measured | open |

## From the independent review and the P3 work (21 Dec 2026)

| ID | Sev | Issue | Evidence | Where | Proposed fix | Closed when | State |
|---|---|---|---|---|---|---|---|
| I16 | S1 | Weather was read at the middle of the final fire extent, which is future information | verified; correcting it moved the point a median 2.8 km, at most 26.6 km | `tools/build_progressions.py` | read at the first mapped cells | rebuilt, layers unchanged | **closed** |
| I17 | S1 | No-growth cases were dropped by looking at the future | verified | `tools/benchmark.py` | benchmark F keeps them; G is labelled conditional | F reported | **closed** in P3; F shows the model handles quiet cases poorly (I25) |
| I18 | S1 | Folds chained 68 of 99 fires into one group | verified | P2 splits | start-date folds with a 1-day and 10 km purge; year, region and 30 km checks | P3 reported | **closed** in P3 |
| I19 | S2 | Unknown-time cells were removed before predicting | verified | P2 `truth` | predict every candidate, mask afterwards; test | test passes | **closed** |
| I20 | S2 | Little new growth scores near zero IoU | under 20 ha of NEW growth (by truth, not small fires): 0.047 in A7 | model | measured apart in P3 | cause reported | cause reported (`TRACKER.md`, P3); not fixed |
| I21 | S1 | Holdout scorer excluded training fires by final-extent centroids | verified, never run | `tools/holdout_score.py` | first-map positions; gated on GO and owner approval | code review | **closed** |
| I22 | S2 | Exact truth at a fixed horizon mostly exists at or after a fire's last map (86% of progressions are contiguous) | label counts, `PROTOCOL_P3.md` | data | observations with real revisit times | such data used | open |
| I23 | S1 | The benchmark chose its cases by exact name, so a sealed G run would have scored F cases | found by smoke test before any real run | `tools/benchmark.py` | match the prefix; test | test passes | **closed** |
| I24 | S2 | The growth benchmark's horizon is the time of the next map, which follows fire activity | read | G | report F as the forecasting result | stated | open, by design |
| I25 | S1 | The forecaster cannot tell when a fire has stopped: a cell called in 76% of quiet cases (P4 did not fix it: I30) | P3, `results_F.json` | tree model | predict growth first, then place; data with quiet periods | P3-style GO | open |
| I26 | S2 | The wind-ellipse baseline gives near-certain spread on a few fires, which inflates Brier gains over it | `evidence/P3/diagnose.txt` | `benchmark.columns` | bounded wind terms, declared in a new protocol | baseline stable | open |
| I27 | S2 | Probabilities are too high above 0.35; isotonic recalibration fixes the average error but triples expected area on quiet cases | P3 calibration tables | tree model | calibrate after the growth step | reliability and area both pass | open |
| I28 | S2 | P3 candidate fails IoU against two simple models on F and against the engine forward in time | `evidence/P3/` | model | see I25 | GO | open, NO-GO |
| I29 | S1 | "No growth" labels are unverified: 212 of 221 quiet fixed-horizon cases lie past a fire's last map; VIIRS contradicts 21 and cannot see 112 | `evidence/P4/label_audit.json` | data | records with times observed with no spread (`requests/data_request.md`) | verified quiet cases scored | open |
| I30 | S1 | P4 growth-aware combination is worse than V0: Brier skill -0.02 against 0.15, and -0.78 forward in time | `evidence/P4/results.json` | `tools/p4.py` area step | none on these incidents; the ablation result is a hypothesis for new data only | a new protocol on new fires | open, NO-GO |
| I31 | S1 | The 80% new-area range covers 69% of cases forward in time (79% cross-fold), so it may not be shown as reliable | `evidence/P6/results.json` | uncertainty | calibrate on more years or new fires; new protocol | gate passes both ways | open |
| I32 | S2 | The forecaster drops to distance-only after 3 h without weather, though in replay V0 with 6 h old weather still scored above it | `evidence/P6/results.json` | `forecaster.MAX_AGE_MIN` | decide the limit on new fires, not on these | limit set on new data | open |
| I33 | S2 | Forecaster crashed on a perimeter cell outside the map and divided by zero on two reports of one time | found building P6, test added | `tools/forecaster.py` | abstain; merge same-time reports | test passes | **closed** |
| I34 | S2 | Ignition static layers are later than many backtest years (greenness 2019-21, land cover 2021, roads 2026) | `evidence/P9/results.json` | `tools/get_nilgiris.py` | layers dated before each year | such layers used | open; the served model is causal for these only from 2022, and the model without them is much worse (AP 0.086 against 0.108) |
| I35 | S2 | Fires are grouped using all detections: 130 of 2638 first detections are later merged into another fire | `evidence/P9/results.json` | `get_nilgiris.history` | group with detections up to each date | table rebuilt | open |
| I36 | S2 | Ignition serving inputs carried the map day's own weather and the live simulator wind, unlike the training of a leak-free model | `evidence/P9/results.json` | `ai_region.predict` | day-before inputs, no wind substitution | research inputs rebuilt and checked | **closed** for the research model |
| I37 | S2 | The source-type filter (FIRMS `type == 0`, set from the whole archive) and the cloud-on-the-day sample filter use information not known that morning | read | `get_nilgiris.history` | state it; evaluate without the cloud filter | measured | open, not measured |
| I38 | S1 | Organiser data: forecast is weak (CAL01 diagnostic: 60-minute AP 0.16, skill 0.03) and under-predicts new area even from the true state | `evidence/PS1v3/scores.json` | `tools/ps1.py` | front speed from successive estimates, after I39 | better on data never scored | open |
| I39 | S1 | Organiser data: **dominant bottleneck**. The state estimate misses 48% of affected and 94% of burning cells (CAL01) | `evidence/PS1v3/scores.json`, `decomposition.json` | `tools/ps1.py` `front` | arrival-time estimate over space and time, developed on simulations | gate on simulated fires, then unseen data  | open: v4 passed on simulated fires (`evidence/STATE/`), unverified on real truth |
| I40 | S2 | Organiser data: no task statement or output format; north direction and crew resources are assumed or unused | package | owner | get the statement | owner supplies it | open |
| I41 | S2 | On the organiser map the product engine hardly spreads (1 ha in 12 h) | app run, 21 Dec | `engine` (see I01) | see I01 | see I01 | open |
| I42 | S2 | Organiser forecasts: 30 minutes is a constant-rate split of 60, supported by no data | `REPORT.md` | `tools/ps1.py` | real 30-minute perimeters | tested on such data | open |
| I43 | S2 | V0-lite, the model fitted to the package's inputs, missed its gate against distance only | `evidence/V0lite/results.json` | `tools/v0lite.py` | more one-hour cases | gate passed | open, experimental |
| I44 | S2 | State v4 assumes one front from the ignition: spot fires missed, barriers do not stop it | read, `PROTOCOL_STATE.md` | `tools/fire_state.py` | arrival over the burnable grid, extra origins | simulated gate with these cases | open |
