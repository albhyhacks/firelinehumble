# Organiser data, version 2: nothing learned from the organiser files. Declared 21 Dec 2026, about 23:30 IST

Owner's rule: the package is evaluation-only. No fitting, calibration or selection on its outcomes, including
`historical_transitions.csv`; no scoring without approval. The first pipeline (`PROTOCOL_PS1.md`) broke this and is
quarantined. **Contamination:** its CAL01 scores were seen before this design.

## Input audit (inputs only; truth values not read)
| Requirement | Before | Defect | Severity | Fix |
|---|---|---|---|---|
| 4096 cells from 4186 rows | dedupe by cell | none (90 exact copies, no conflicts) | - | - |
| Feet, km/h, pct | converted | none | - | - |
| Thermal hot | learned from truth | used truth | high | 0.70, the valley of the input distribution |
| Conflicting readings (200 same cell and step differ by over 0.5) | latest wins, tie arbitrary | not deterministic by rule | medium | quality-weighted mean |
| Cell never seen | zero features | silence read as cool | high | neighbours and enclosed holes; marked unknown |
| Burnout | none | burning accumulates | high | burn duration from arrived readings |
| Wind (abrupt shifts near steps 24, 48; spikes to 55 m/s) | mean | spikes move it | medium | median of the newest 3 steps |
| North direction, wind "from" | assumed | unchecked | medium | confirmed: new hot cells drift with +y after +v wind |
| Gust, rain history | absent | V0 cannot run | high | none; not invented |
| 30-minute horizon | simulated | no real data supports it | high | stated; constant-hazard split of 60 minutes |

For the organisers: output format and threshold, whether transitions may be used to fit, burn duration, crew rules.

## Candidates (none learned from the package)
`none` (no new spread); `distance` (V0's distance-only fallback, learned in Portugal at 1 h and longer);
`engine` (the product engine, stock settings, from the cells estimated burning).

## Primary candidate: chosen on independent data only
Portuguese development fires, 1-hour horizon, same cases for all: highest Brier skill of `none` (0), `distance`,
`engine`; ties by IoU. This is the only real evidence at 60 minutes; it is not evidence about the organiser world.

## Frozen, then scored only with approval
Predictions and their checksums are written first. `tools/ps1_score.py --owner-approved` scores them on CAL01: IoU at 0.5
and 0.2, precision, recall, average precision, Brier and skill, false alarms, misses, area error, calibration error; and
again with the true present state in place of the estimate, to see which error dominates. No candidate is promoted on it.

## Addendum, about 23:33, before any organiser scoring: one candidate that can run on these inputs
V0 is the best model on the independent 60-minute cases but needs gust, rain history and time of day, which the package
lacks. **V0-lite** is V0's procedure (same folds, purge, settings and threshold rule) without those five columns, trained on
Portuguese development fires only. **Gate against `distance`, 1-hour cases:** Brier skill gain with a 95% range above 0,
and IoU not lower. Pass: it becomes the organiser primary, supported at 60 minutes. Fail: `distance` stays. One run.
Contamination note: these development fires have been used many times; this is not an untouched test.

## Addendum 2, about 23:50: a fire estimate that expects false readings (v3 fusion). Declared before running
Seen in CAL01 **inputs**: hot readings form a front moving out from the ignition, inside a background of false ones that
the quality hint does not separate. v2 treats any hot reading as fire and gives speckle over the whole map.
**v3:** false-hot rate from readings of cells farther from the ignition than one cell per step could reach; for every
6-step window, hot and all readings in the 5x5 cells around each cell, likelihood ratio against a hot rate of 0.5 in fire,
prior 0.02; affected = chance 0.5 or more in any window, only the region connected to the ignition, holes filled;
burning = the newest window. These constants are set by this reasoning, not tried out.
**Gate, truth-free, CAL01 only:** state built without one sensor source must rank that source's readings of the last 6
steps (hot or not) with higher AUC than v2's, for burning, for all four sources held out. Pass: v3 feeds the organiser
forecasts. Fail: v2 stays. It tests agreement with sensors, not with the fire.

## Addendum 3, 22 Dec about 00:05: one diagnostic scoring of CAL01, approved by the owner
Condition: organiser rules permit it. None were found in the package or repository; recorded as a limitation.
Once, on the frozen v3 predictions. 30 and 60 minutes apart; also from the true present state. CAL01 was exposed before,
so this is a diagnostic, not validation. Nothing is retrained, recalibrated, selected or promoted from it.
The scorer gained alignment checks, per-checkpoint figures and a run-once guard, committed before the run.
