# v5.2 results (22 Dec 2026)

**Verdict: v5.2 is NOT qualified, so it is not integrated.** It passes 10 of the 12 gates, including every accuracy gate against v4, v5.1 and the hot-union baseline, and fails 5 (barrier false alarms) and 7 (inference time).
All results are **simulated** (SIM2 worlds X and base). No real fire could be scored: none has both sensor readings and 30/60-minute truth available here. Not a real-world accuracy figure; 90% was not reached and is not claimed.

Protocol: `PROTOCOL_V52.md` (frozen before the test seeds). World X test seeds 7000-7059 (60 fires), base world 7100-7129 (30), stress 8000-8007, each once.

## World X (60 fires)
| Mean over fires | v3 | v4 | v5 | v5.1 | v5.2 | hot-union |
|---|---|---|---|---|---|---|
| Affected IoU | 0.141 | 0.242 | 0.412 | 0.383 | 0.544 | 0.394 |
| Affected precision | 0.929 | 0.727 | 0.792 | 0.792 | 0.751 | 0.474 |
| Affected recall | 0.145 | 0.306 | 0.471 | 0.434 | 0.702 | 0.776 |
| Affected area error (share) | 0.843 | 2.075 | 0.528 | 0.570 | 0.818 | 18.763 |
| Affected calibration error | 0.224 | 0.195 | 0.131 | 0.134 | 0.098 | 0.241 |
| Burning IoU | 0.037 | 0.054 | 0.148 | 0.140 | 0.150 | 0.000 |
| Spot-fire recall | 0.000 | 0.004 | 0.090 | 0.080 | 0.314 | 0.546 |
| False alarms near barriers (gated) | 0.006 | 0.040 | 0.063 | 0.056 | 0.102 | 0.307 |
| New area 60 min: Brier skill | 0.007 | -0.126 | 0.050 | 0.050 | 0.047 | 0.000 |
| New area 60 min: average precision | 0.076 | 0.082 | 0.136 | 0.140 | 0.145 | 0.063 |

## Base world (30 fires, a check)
| Mean over fires | v3 | v4 | v5 | v5.1 | v5.2 | hot-union |
|---|---|---|---|---|---|---|
| Affected IoU | 0.390 | 0.442 | 0.560 | 0.539 | 0.610 | 0.394 |
| Affected precision | 0.899 | 0.755 | 0.771 | 0.769 | 0.714 | 0.439 |
| Affected recall | 0.432 | 0.612 | 0.716 | 0.687 | 0.838 | 0.861 |
| Affected area error (share) | 0.591 | 5.530 | 0.718 | 0.824 | 3.082 | 67.234 |
| Affected calibration error | 0.149 | 0.104 | 0.074 | 0.076 | 0.062 | 0.218 |
| Burning IoU | 0.117 | 0.148 | 0.220 | 0.219 | 0.228 | 0.000 |
| Spot-fire recall | 0.000 | 0.012 | 0.178 | 0.164 | 0.369 | 0.613 |
| False alarms near barriers (gated) | 0.009 | 0.022 | 0.044 | 0.033 | 0.051 | 0.264 |
| New area 60 min: Brier skill | 0.024 | 0.042 | 0.085 | 0.081 | 0.077 | 0.000 |
| New area 60 min: average precision | 0.097 | 0.127 | 0.180 | 0.168 | 0.173 | 0.055 |

## Gates (world X; v5.2 minus other, mean and 95% range over fires)

| # | Gate | Result | Verdict |
|---|---|---|---|
| 1 | burning IoU vs v4, low end > 0 | +0.096 (+0.077 to +0.116) | pass |
| 2 | affected IoU vs v4, low end > 0 | +0.302 (+0.256 to +0.349) | pass |
| 3 | calibration not worse than v4 by 0.01 | -0.096 (-0.127 to -0.067) | pass |
| 4 | spot recall up vs v4, precision not down 0.05 | recall +0.310 (+0.246 to +0.377); precision +0.024 (-0.014 to +0.066) | pass |
| 5 | barrier false alarms lower than v4 | +0.062 (+0.038 to +0.089) | **fail** (0.102 against 0.040; not relaxed) |
| 6 | 60-min skill not below -0.01 vs v4 | +0.173 (+0.034 to +0.441) | pass |
| 7 | one-process time at most 20 s | max 36.72 s, median 1.72 s (base world: max 30.01 s) | **fail**: two v5.1 runs per checkpoint |
| 8 | stress cases, affected IoU not below v4 | all 6 pass (table below) | pass |
| 9 | affected IoU vs v5.1, low end > 0 | +0.161 (+0.125 to +0.194) | pass |
| 10 | affected IoU vs hot-union, low end > 0 | +0.150 (+0.119 to +0.182) | pass |
| 11 | 60-min AP not below v5.1 by 0.01 | +0.005 (-0.001 to +0.011) | pass |
| 12 | calibration not worse than v5.1 by 0.01 | -0.036 (-0.048 to -0.025) | pass (better) |

## Stress cases, mean affected IoU (8 fires each)

| Case | v3 | v4 | v5.1 | v5.2 | hot-union |
|---|---|---|---|---|---|
| baseline | 0.108 | 0.220 | 0.433 | 0.600 | 0.458 |
| silent_2h | 0.082 | 0.223 | 0.418 | 0.566 | 0.437 |
| one_source | 0.006 | 0.100 | 0.188 | 0.188 | 0.185 |
| late_packets | 0.095 | 0.180 | 0.386 | 0.517 | 0.426 |
| conflicting_source | 0.301 | 0.272 | 0.340 | 0.590 | 0.428 |
| clock_offset | 0.108 | 0.209 | 0.382 | 0.591 | 0.458 |

v5.2 equals v5.1 in `one_source` (0.188): with one source there is little evidence to add.

## What improved, and what did not
- **Fire state:** affected IoU 0.544 against 0.383 (v5.1) and 0.242 (v4) in world X; 0.610 against 0.539 and 0.442 in the base world. It also beats the hot-union baseline (0.394, 0.394), so the gain is not only gap-filling: the union has precision 0.47, v5.2 0.75.
- **Spot fires:** recall 0.31 against 0.08 (v5.1) and 0.004 (v4). The union finds more (0.55) but at precision 0.47 and with 0.31 false alarms near barriers.
- **Noise handling and reliability:** calibration error 0.098 against 0.134 (v5.1) and 0.195 (v4); the inverted-source stress case: 0.59 against 0.34 (v5.1) and 0.27 (v4).
- **30/60-minute forecasts:** average precision 0.145 against 0.140 (v5.1) and 0.082 (v4); Brier skill 0.047, unchanged from v5.1 (0.050) within noise. The forecast was not the target and has not improved materially; the scale and blur set in M2 are unchanged.
- **Costs:** false alarms near barriers rise to 0.102 (v5.1 0.056, v4 0.040); area error rises in the base world (3.1 against 0.8), mostly from early small fires; the time gate fails because two runs double the cost. A single run (the cost of v5.1, itself 15-18 s on the largest fires here) would not remove the barrier failure.
- **Barrier gate.** The declared gate 5 compares false-alarm rates with v4, which flags few cells everywhere (`DIAG_RESULTS.md`); no candidate that finds more of the fire can pass it, and it is not specific to barriers. I did not change it. A barrier-specific gate (false alarms near barriers against false alarms elsewhere) needs the owner's decision and fresh seeds.

## Isolating what limits accuracy (v5.2 on dev seeds 100-111, steps 42 and 66, `isolation.json`)

| Input | affected IoU | precision | recall |
|---|---|---|---|
| actual readings | 0.546 | 0.784 | 0.694 |
| same coverage, noise-free values | 0.639 | 0.852 | 0.735 |
| dense (25% of cells every 6 steps), noisy | 0.766 | 0.863 | 0.871 |
| dense, noise-free | 0.780 | 0.862 | 0.893 |

- **Sensor noise** accounts for about 0.09 of IoU (0.546 to 0.639 at the same coverage).
- **Coverage** (how many cells are read, when) accounts for a further 0.13 (0.639 to 0.766): only 41% of affected cells are ever read after they ignite in the simulated deployment.
- **Fire physics / model** is what is left: with complete clean data v5.2 reaches 0.78, not 0.9 or 0.999. The shortfall is the model's false alarms (precision 0.86) and its handling of cells that burned between readings.
- **Insufficient training data** cannot be tested here: no independent real data pairs readings with progression (`PHASE1_AUDIT.md`), so nothing was trained; v5.2 has no learned weights, only six constants set on simulated development seeds.
So 90% is out of reach in this simulated world mostly because of **sensor coverage and noise (about 0.22 of IoU together)**, then model false alarms; the physics term for the 30/60-minute forecast is a separate, untouched gap (Brier skill 0.05).

## Real-world status
No real result. The organiser data was not used; CAL01, BLIND01, BLIND02 and the sealed holdouts were not touched. FireMan, IGNITE and Konza do not support training (`PHASE1_AUDIT.md`). The real 60-minute baselines (44 observed cases, 30 fires) are unchanged and v5.2 cannot be run on them (no sensor readings).

## Disclosures
Six constants (radius 1, 2 hot cells, gate 0.05, 4 cells for a strong cluster, probability 0.9, 2 runs) were chosen among 13 variants on development seeds 200-223; the test seeds were not used for choosing. The hot-union baseline was defined before the test. The union and v5.2 share the simulator's hot-reading convention (value above 0.5), which suits SIM2; with other sensors the threshold would have to be learned per source.
The estimator, the simulator and the gates were written by the same designer; the world X conditions were set after v5 was seen.

## Decision
v5.2 is retained as experimental code (`tools/arrival52.py`) and is **not integrated**: the research page and the default engine are unchanged. To make it qualify, the owner must decide on gate 5, and the time gate needs a faster v5.1 (or one run); both need a fresh protocol and fresh seeds (7000-7059, 7100-7129 and 8000-8007 are used).
