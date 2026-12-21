# Fireline three-track tracker

This is the one status file for the work after `Fireline_Claude_Handover.md` (21 Dec 2026). The handover and the three earlier
sprint folders stay as the historical record. Research and simulation only. Not for firefighting or evacuation decisions.

Status words: **PASS**, **FAIL**, **NO-GO** (ran, did not meet its rule), **BLOCKED** (needs something we do not have),
**NOT STARTED**, **TODO**.

Criteria and budgets below were written on 21 Dec 2026 before any experiment of this sprint. They are not edited afterwards.
Results go in the status board and the log.

## Status board

| ID | Task | Depends on | Status | Evidence |
|---|---|---|---|---|
| A0 | Reconcile receipts, freeze baseline identity (H0) | none | TODO | |
| A1 | Validate historical measurements | A0 | TODO | |
| A2 | Independent evaluator and frozen splits (H1) | A0, fixtures; A1 for the real-fire run | TODO | |
| A3 | Calibrate and compare propagation models (H3) | A1, A2 | TODO | |
| A4 | Unseen geographic regions | A3 GO; fresh data for a real claim | NOT STARTED | |
| B1 | Audit ignition model leakage | none | TODO | |
| B2 | Dynamic weather and observation updates | A3 GO | NOT STARTED | |
| B3 | Forecast uncertainty | A3 GO, B2 | NOT STARTED | |
| B4 | Hybrid ML corrections | A3 GO, A4, B2, B3 | BLOCKED | no qualified physical baseline |
| C1 | Shared-lock contention | none | TODO | |
| C2 | Replay discrepancy | none | TODO | |
| C3 | Deterministic execution | none | TODO | |
| C4 | Offline integration | C1, C3 | TODO | |
| R | Release and organiser benchmark (H7) | all above, organiser package, fresh fires | BLOCKED | |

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
