# v5.2: evidence first, then the model. Declared 22 Dec 2026 about 18:40 IST, before any test seed (two-hour run began 18:28)

**Why.** `DIAG_RESULTS.md`: with complete readings v5.1 reaches IoU 0.57 where the plain union of hot readings reaches 0.999; with
the actual readings a dilated union matches v5.1 within 0.02. Fit-based selection of runs gave +0.056 of IoU over a single run.
**Candidate v5.2** (`tools/arrival52.py`), a thin layer over v5.1, which is used unchanged:
1. run v5.1 twice (seeds k and k+1000) and keep the run with the better mean log-likelihood (never truth);
2. evidence: cells with a hot arrived reading (value above 0.5; below 0.5 for a source v5.1 reads upside down), kept where at least
   2 hot cells lie within a 7x7 window, dilated by 1 cell, burnable only; accepted where the model's own blurred chance of fire is above 0.05,
   or where at least 4 hot cells lie in the window (a solid cluster, which is how a spot fire shows); evidence cells get probability 0.9
   (higher of that and the model's); the 30/60-minute new-area chances are scaled down in the cells that evidence adds.
Parameters (radius 1, 2 hot cells, gate 0.05, strong 4, p 0.9, 2 runs) were chosen on **development seeds 200-223** of world X among
13 variants shown in `evidence/V52_dev.json`/`V52_dev2.json` (best IoU 0.542 against 0.470 for the best of two v5.1 runs there).
Not trained: no independent data exists that could train it (`PHASE1_AUDIT.md`); nothing uses organiser data.

**Tests (fresh seeds, each run once on frozen code).** World X seeds 7000-7059 (60 fires); base world seeds 7100-7129 (30 fires,
conditions v5 met before); stress seeds 8000-8007 (8 fires per case; the five M2 cases). Checkpoints 18, 30, 42, 54, 66.
Models: v3, v4, v5, v5.1, v5.2, and the **hot-union baseline** (any hot reading, dilated 2 cells, no minimum count, as in the diagnostics).
Metrics as before (IoU, precision, recall, area error, 8-bin calibration error, AP and Brier skill of the 60-minute new-area chance).

**Pass (world X; paired over fires; 95% ranges by resampling fires). Existing gates unchanged:**
1-6 and 7 as in `PROTOCOL_V51.md` against v4 (including 5, barrier false alarms lower than v4's, which v5 and v5.1 failed and which
is **not** relaxed); 8 stress: v5.2 affected IoU not below v4's in all five cases. **Added:** 9 affected IoU gain over v5.1, low end above 0;
10 affected IoU gain over the hot-union baseline, low end above 0; 11 new-area AP at 60 min not below v5.1's by more than 0.01;
12 calibration error not worse than v5.1's by more than 0.01. The base-world run is reported with the same gains (a check, not a gate).
**All pass: v5.2 is simulator-qualified and may enter the experimental comparison mode only.** Any miss: not integrated, miss reported.
Real fires: no real fire has both sensor readings and 30/60-minute truth available to this project, so nothing real can be scored; the
truth-free held-out-sensor AUC on organiser inputs (`tools/m2_sensors.py` idea) is not rerun here. 90% is not claimed or expected.
