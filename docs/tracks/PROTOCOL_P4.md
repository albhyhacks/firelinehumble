# P4: growth-aware forecasting. Written 21 Dec 2026, 21:00 IST, before any P4 model ran

P3 and its results stay as they are. Sealed fires are not loaded. Deadline: 5 h; model experiments at most 90 min.

## Labels, audited first (`tools/label_audit.py`, `evidence/P4/label_audit.json`; counts only, no model)

Of P3 benchmark F's 221 quiet cases: **9 lie inside a fire's mapped record** (a later progression starts at or after t+h);
**212 are past the last map**, i.e. end-of-record censoring, not observed non-growth. VIIRS hotspots on new ground
contradict 21 of them; 112 had no satellite pass in the window; the rest (88) had old-ground hotspots or nothing nearby
(9 of them inside the record). The same hotspot test finds 67% of real growth when a pass happened. So **no quiet label here is
verified**, and nothing in P4 can support a claim that the model knows when a fire has stopped.

**Primary set:** P3's F cases without the 21 contradicted ones (their truth is unknown). The full P3 set is reported too.

## One candidate, no search

Same F cases, horizons, purged folds, buffer and issue-time features as P3. Reused unchanged: the saved per-case scores of V0
and the four simple baselines.
1. **Growth:** logistic regression (C = 1) on case-level issue-time features: burned area, last growth rate and speed, age,
   hours since the previous map, share of freshly burned ground, horizon, hour, weather, burnable share around.
2. **Area if it grows:** ridge (alpha = 1) on log new hectares, growth cases only, same features; expected value by Duan smearing.
3. **Where, if it grows:** V0's tree model (15 leaves, 200 rounds, A7 features) trained on growth cases only.
Combination: the spatial chances are shifted in log-odds so that they sum to the expected area, then multiplied by the growth
chance. No threshold switches any part off. Cell threshold picked on inner folds as in P3.
Ablation, reported and never adopted: the same without step 2. Nothing else is tried. One run; a rerun only for a code
fault, and said so.

## Reported

IoU, Brier skill, AP, calibration error, expected-area ratio; missed growth (growth case with no cell called), false alarms
(quiet case with any cell called, expected ha); new growth under 20 ha; growth AUC and Brier of the growth chance; by quiet
tier; forward in time (2019-2024, earlier years only); p95 latency.

## Gates (primary set; all must pass)

1. Brier skill gain over V0, 95% range above 0 (ranges redraw start dates).
2. IoU gain over V0 at least 0.
3. Brier skill and IoU above disc, wind ellipse, persistence and frozen engine, 95% ranges above 0.
4. Median expected-area ratio on growth cases 0.67 to 1.5.
5. Quiet cases with any cell called: at least 10 points fewer than V0, and lower median expected ha; missed growth at most
   5 points above V0.
6. Calibration error no higher than V0's.
7. Forward in time: both gains above 0 over V0 and over each simple baseline.
8. p95 latency under 5 s.

**GO** means: a research candidate fit to *ask* the owner to score on the sealed fires, under the label limit above.
**NO-GO** means V0 stays the research candidate. Either way the product's engine is unchanged.
