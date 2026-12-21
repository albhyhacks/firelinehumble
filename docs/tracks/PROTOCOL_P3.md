# P3: protocol after independent review (21 Dec 2026, before any P3 run)

Replaces `PROTOCOL.md` (P2) for new work. A7's results stay as historical evidence, run at commit 8709dbf, results committed in a51cb6b,
with P2's flaws: weather read at the middle of the final extent, no-growth cases excluded by future truth, one group of 68 of
99 fires, scored cells that dropped unknown-time cells before predicting. A7b was stopped before any variant reported.
Known before writing this: A7's results, and label-availability counts on development fires (no model).
Sealed fires stay sealed; `holdout_score.py` has never run. Aggregate counts over all 145 built fires (intervals, sizes,
unknown share) were printed when the data was first built; no model output or per-fire outcome of a sealed fire was seen.

**Issue-time information.** Cells burned by t and when; static layers; weather up to t read at the middle of the cells of the
fire's **first** map. Candidate cells: unburned, burnable, within min(500 m + 3000 m/h x H, 10 km) of a burned cell. Every
candidate gets a prediction. The evaluation mask (dropping cells burned at an unknown time) is applied afterwards.

**Benchmark G, conditional on growth** (comparable with A7). Issue at a map time, horizon to the next map (at most 24 h),
only where new ground burned. The horizon itself comes from when the next map was made.

**Benchmark F, forecasting.** Issue at every map time, including the last. Horizons 1, 3, 6, 12 h, chosen before looking. A case
is used only if what had burned by t+H is exact: no progression spans t+H. Cases past a fire's last map also need at most 5% of
its burned cells of unknown time. No-growth cases are kept. Limit: they are nearly all at or after the last map, so pauses
in the middle of a fire are hardly tested.

**Splits.** Five folds of whole start dates, balanced by case count. When fitting for a test set, training fires within 1 day
of, or 10 km (first map to first map) of, any test fire are removed. Settings and thresholds come from inner folds purged the
same way. Ranges redraw start dates. Secondary, never used to choose:
(a) forward in time: each year from 2019 predicted from earlier years only; (b) leave one latitude band out (north of 40.8,
39.2 to 40.8, south of 39.2); (c) a 30 km buffer. (b) and (c) use the chosen settings.

**Models.** No growth; disc, wind ellipse, persistence; frozen engine. Fitted engine dropped: A7 found it worse than no
growth. Trees: V0 (A7 features), V1 (plus spread direction, upwind distance, path terrain, fire weather), each with 15 or 31
leaves, 200 rounds; V3 = V1 with isotonic calibration fitted on inner out-of-fold forecasts.

**Scores.** As P2, per fire then over fires. IoU only on cases with growth. Brier skill is 1 - mean Brier / mean Brier of zeros.
F adds: quiet cases (no growth): expected ha and share with any cell called burned; AUC of expected area for growth against none.
Calibration table and expected calibration error on held-out forecasts.

**Early stage** (known at issue): burned area under 50, 50 to 500, over 500 ha; first map of a fire. For new growth under 20 ha
(truth-based, diagnosis only): base rate, precision, recall, IoU allowing one cell of position error, best IoU at any threshold.

**Choosing** (on F): the tree variant with the best Brier skill; it replaces V0 only if its paired Brier gain over V0 has a 95%
range above 0 and its G IoU is not lower.

**GO** (on F, and G where IoU): against **each** of disc, wind ellipse, persistence and frozen engine, paired Brier-skill gain and
IoU gain with 95% ranges above 0; median expected-area ratio on growth cases 0.67 to 1.5; both gains above 0 forward in time;
p95 latency of one forecast under 5 s on an idle machine.

**Holdout.** Only after GO, a committed candidate and an explicit word from the owner.

**Budget.** 8 GB disk in all, 5 GB download, this laptop, 3 h per run.
