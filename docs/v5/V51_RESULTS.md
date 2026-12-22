# v5.1 results (22 Dec 2026)

**Verdict: v5.1 is NOT simulator-qualified.** Against v4 it passes 1, 2, 3, 4, 6, 7 (on the declared six fires) and **8 (all five stress cases, including the inverted source that v5 failed)**, and fails 5 (barrier false alarms). It brings **no measurable gain over v5**: it fails 9-12, so no accuracy improvement is claimed.
Simulated world X only (`PROTOCOL_V51.md`): test seeds 5000-5029 and stress seeds 6000-6011 were each run once, on frozen code. Not real-world accuracy.

| Mean over 30 fires | v3 | v4 | v5 | v5.1 |
|---|---|---|---|---|
| Burning IoU | 0.044 | 0.045 | 0.154 | 0.151 |
| Burning precision | 0.327 | 0.264 | 0.405 | 0.410 |
| Burning recall | 0.062 | 0.069 | 0.211 | 0.202 |
| Affected IoU | 0.110 | 0.189 | 0.394 | 0.381 |
| Affected precision | 0.921 | 0.758 | 0.819 | 0.824 |
| Affected recall | 0.123 | 0.253 | 0.444 | 0.427 |
| Affected area error (share) | 0.865 | 0.910 | 0.467 | 0.497 |
| Affected calibration error | 0.254 | 0.228 | 0.158 | 0.160 |
| Spot-fire recall | 0.000 | 0.002 | 0.116 | 0.078 |
| False alarms near barriers (gated metric) | 0.007 | 0.034 | 0.047 | 0.050 |
| False alarms, never-yet-burned cells near a barrier | 0.003 | 0.021 | 0.027 | 0.027 |
| False alarms, never-yet-burned cells elsewhere | 0.002 | 0.011 | 0.029 | 0.024 |
| New area 60 min: Brier skill | 0.013 | 0.002 | 0.040 | 0.038 |
| New area 60 min: average precision | 0.079 | 0.087 | 0.130 | 0.129 |

## Criteria

| # | Criterion | Result | Verdict |
|---|---|---|---|
| 1 | burning IoU gain over v4, low end > 0 | +0.106 (+0.083 to +0.131) | pass |
| 2 | affected IoU gain over v4, low end > 0 | +0.192 (+0.132 to +0.253) | pass |
| 3 | calibration not worse than v4 by 0.01 | -0.069 (-0.100 to -0.040) | pass |
| 4 | spot recall up over v4, precision not down 0.05 | +0.077 (+0.040 to +0.117); precision +0.066 (+0.029 to +0.108) | pass |
| 5 | barrier false alarms lower than v4 | +0.016 (-0.004 to +0.043) | **fail** |
| 6 | 60-min skill not below -0.01 vs v4 | +0.036 (+0.024 to +0.049) | pass |
| 7 | serial time at most 20 s (6 fires) | max 6.97 s, median 1.46 s | pass on the declared six fires; but the parallel maximum was 26.33 s (v5 21.87 s), so the largest fires were not timed serially |
| 9 | affected IoU vs v5, low end >= -0.02 | -0.013 (-0.041 to +0.014) | **fail** (low end -0.041) |
| 10 | affected area error lower than v5 | +0.031 (-0.013 to +0.074) | **fail** |
| 11 | spot recall not lower than v5 | -0.037 (-0.077 to -0.003) | **fail** (v5.1 is lower) |
| 12 | barrier false alarms lower than v5 | +0.003 (-0.004 to +0.010) | **fail** |

## Stress cases (criterion 8), mean affected IoU

| Case | v3 | v4 | v5 | v5.1 | v5.1 not below v4 |
|---|---|---|---|---|---|
| baseline | 0.217 | 0.327 | 0.460 | 0.437 | yes |
| silent_2h | 0.187 | 0.297 | 0.436 | 0.428 | yes |
| one_source | 0.007 | 0.129 | 0.324 | 0.317 | yes |
| late_packets | 0.193 | 0.283 | 0.458 | 0.422 | yes |
| conflicting_source | 0.364 | 0.376 | 0.352 | 0.407 | yes |
| clock_offset | 0.215 | 0.321 | 0.459 | 0.439 | yes |

Criterion 8: pass. The inverted-source case, which v5 failed in M2, now goes the right way (v5.1 0.407, v4 0.376, v5 0.352); with 12 seeds and the run-to-run noise noted below, that is evidence the flag works, not a measured size of benefit.

## What the data say
- The profile paid off for the one thing it targeted: the fused jitted posterior removed the per-call overhead (serial six-fire max 7 s, median 1.5 s).
- The sign flag found an inverted source in every development fire I looked at (flag 1.0 on the inverted drone, 0.0 elsewhere), but run-to-run noise in a single fire (IoU 0.25 to 0.44 from the seed alone) is as big as the effect, so the stress means are noisy at 12 seeds.
- Barrier false alarms: **the gated metric is not specific to barriers.** v5 flags never-yet-burned cells near barriers (0.027) about as often as elsewhere (0.029), v5.1 likewise (0.027 against 0.024). v4 scores low because it flags fewer cells everywhere. The gate stays failed as declared; the diagnostic is in the table.
- Spot recall fell slightly (0.116 to 0.078): demanding two hot readings for a new origin makes it miss small spots. The change I expected to help did not.
- Area error and affected IoU did not move. The limit is the information in the readings (burned cells read almost like unburned ones), not the search: more particles or better moves are not the bottleneck I found.

## Disclosures
Development seeds 100-123 were used for several runs and for choosing spread vigour 0.42; no setting was tuned on 5000-5029 or 6000-6011. Estimates vary between random seeds (same fire, different seed: IoU differs by up to 0.2), which none of the confidence ranges here includes.
The designer wrote both the estimator and the simulator conditions.

## Decision
v5.1 is retained as experimental code and **is not promoted**; v5 stays the better experimental candidate, v4 and the frozen release are unchanged. A further cycle would need a replacement spot proposal, a barrier-specific metric declared in advance, repeated runs per fire to measure seed variance, and fresh seeds (5000-5029 and 6000-6011 are used).
