# v5 M2 results: arrival-time estimator (22 Dec 2026)

**Verdict: v5 is NOT simulator-qualified.** It passed criteria 1, 2, 3, 4 and 6 on the test seeds, and failed 5 (barrier false alarms),
7 (time) and 8 (a source with inverted values). It stays experimental, beside v4 and the frozen release. Everything here is
**simulated** (SIM2, an independent stochastic cellular automaton); none of it is real-world accuracy. Criteria: `PROTOCOL_V5_M2.md`.

Test seeds 1000-1029, run once on frozen code (`evidence/M2/test.json`); 22 of the 30 fires had disconnected (spot) pieces.

| Mean over fires | v3 | v4 | v5 |
|---|---|---|---|
| Burning IoU | 0.104 | 0.122 | 0.193 |
| Burning precision | 0.297 | 0.264 | 0.342 |
| Burning recall | 0.137 | 0.196 | 0.281 |
| Affected IoU | 0.418 | 0.375 | 0.485 |
| Affected precision | 0.938 | 0.633 | 0.689 |
| Affected recall | 0.436 | 0.629 | 0.672 |
| Affected area error (share) | 0.529 | 9.631 | 1.116 |
| Affected calibration error | 0.130 | 0.101 | 0.070 |
| Spot-fire recall | 0.000 | 0.001 | 0.057 |
| False alarms next to barriers | 0.001 | 0.025 | 0.032 |
| New area, 60 min: Brier skill (fires with growth) | -0.014 | -0.693 | 0.037 |
| New area, 60 min: average precision | 0.101 | 0.117 | 0.174 |
| New area, 60 min: IoU at chance 0.2 | 0.000 | 0.051 | 0.079 |

## Criteria (v5 minus v4, mean and 95% range over fires)

| # | Criterion | Result | Verdict |
|---|---|---|---|
| 1 | burning IoU gain, lower end above 0 | +0.071 (+0.039 to +0.102) | pass |
| 2 | affected IoU gain, lower end above 0 | +0.110 (+0.048 to +0.173) | pass |
| 3 | calibration error not worse by more than 0.01 | -0.030 (-0.054 to -0.010) | pass |
| 4 | spot recall up, affected precision not down 0.05 | recall +0.056 (+0.021 to +0.097); precision +0.056 (+0.017 to +0.095) | pass (spot recall is still only 0.06) |
| 5 | barrier false alarms lower | +0.007 (-0.011 to +0.027) | **fail**: v5 is slightly worse |
| 6 | 60-minute skill not below -0.01 | +0.731 (+0.029 to +2.106) | pass (v4's front velocity scored -0.69 here, which inflates the gain; v5 0.037 against v3 -0.014) |
| 7 | one process, at most 20 s a checkpoint | max 28.83 s, median 3.63 s over 30 runs | **fail**: the largest fires at the last checkpoints |

v5 against v3 (not a criterion): affected IoU +0.067 (-0.078 to +0.201), burning IoU +0.089 (+0.058 to +0.123). v3 is the most precise of the three (affected precision 0.94) and the least complete.

## Stress cases (criterion 8), seeds 3000-3011, mean affected IoU

| Case | v3 | v4 | v5 | v5 not below v4 |
|---|---|---|---|---|
| baseline | 0.250 | 0.352 | 0.450 | yes |
| silent_2h | 0.206 | 0.340 | 0.439 | yes |
| one_source | 0.063 | 0.141 | 0.275 | yes |
| late_packets | 0.216 | 0.314 | 0.428 | yes |
| conflicting_source | 0.276 | 0.406 | 0.300 | **no** |
| clock_offset | 0.249 | 0.352 | 0.465 | yes |

Criterion 8: **fail**. With one source's values inverted, v5's affected recall rises to 0.88 while precision falls to 0.33: its per-source tables start from the
assumption that hot readings mean fire, and a source that contradicts that is not corrected. v4, which pools by direction, shrugs it off.

## Real inputs, no truth (not a criterion; `evidence/M2/sensors.json`)

Area under the curve for foretelling a held-out sensor's hot readings (CAL01 packets only):

| Held out | burning v3 / v4 / v5 | affected v3 / v4 / v5 |
|---|---|---|
| DRONE_A | 0.595 / 0.699 / 0.686 | 0.502 / 0.507 / 0.568 |
| DRONE_B | 0.627 / 0.688 / 0.674 | 0.544 / 0.566 / 0.61 |
| GROUND_A | 0.604 / 0.653 / 0.648 | 0.532 / 0.573 / 0.595 |
| SAT_A | 0.582 / 0.657 / 0.63 | 0.562 / 0.582 / 0.614 |

On real packets v5 matches v4 for burning cells (a little lower) and is ahead for affected cells. No claim of better accuracy follows.

## What was learned
- The staged, tolerant search made a probabilistic arrival-time model work at all. A first version collapsed to a one-cell fire.
- v5 recovers more of the fire than v4 under sensors that disagree with v4's hot-reading rule, with fewer wild over-estimates (area error 1.1 against 9.6), but it is slower and less robust to a contradicting source.
- Multiple fronts work only weakly: spot recall 0.06. Barriers are respected by the travel model, yet cells next to them are flagged slightly more than v4.
- The forecast needed a front blur and scale (set on development seeds 12-23) to be better than no forecast at all; it is a calibration, not new skill.

## Development-time disclosure
Dev seeds 0-29 were looked at repeatedly while building. The simulator's overall vigour was set so fires fill a third of the map. Test and stress seeds were each run once. The designer had seen CAL01 scores, v4 results and the M1 data audit.

## Next, not run
1. Learn each source's sign (a prior that allows inverted tables) and test on fresh stress seeds.
2. Speed: cache fields for clock-only moves, and move the sweeps into numba across particles.
3. Add a barrier-edge term to the likelihood tolerance (the neighbour-cell mixing is likely why cells beside barriers leak).
These changes would be a new candidate with its own protocol and fresh seeds; the present test and stress seeds are used up.
