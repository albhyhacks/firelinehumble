# v5.3 results (22 Dec 2026)

**Verdict: v5.3 is NOT qualified; nothing is integrated.** It passes every gate except two: the original barrier gate 5 (reported, as agreed) and the new gate 13 (affected IoU not below v5.2's by more than 0.03; the lower end is -0.038).
It does deliver what the cost and barrier changes aimed at: time passes (serial max 18.1 s, v5.2 36.7 s), barrier excess and global false alarms are below v5.2's. The price is 0.026 of IoU and 0.06 of spot recall.
All **simulated** (SIM2 world X). Not real-world accuracy; 90% not reached and not claimed. Protocol `PROTOCOL_V53.md` (frozen before the test): seeds 7200-7239 (40 fires) and stress 8100-8105, each run once.

## World X test, mean over 40 fires

| | v4 | v5 | v5.1 | v5.2 | v5.3 | hot-union |
|---|---|---|---|---|---|---|
| Affected IoU | 0.283 | 0.451 | 0.438 | 0.558 | 0.532 | 0.407 |
| Affected precision | 0.753 | 0.800 | 0.801 | 0.744 | 0.770 | 0.472 |
| Affected recall | 0.358 | 0.541 | 0.527 | 0.725 | 0.670 | 0.788 |
| Affected area error (share) | 3.403 | 0.673 | 0.803 | 2.385 | 1.833 | 26.351 |
| Global false alarms (never-yet-burned cells) | 0.018 | 0.031 | 0.031 | 0.054 | 0.041 | 0.229 |
| Barrier excess (near-barrier minus elsewhere) | 0.003 | -0.001 | -0.003 | 0.004 | -0.002 | 0.012 |
| False alarms near barriers (original gate 5) | 0.040 | 0.055 | 0.052 | 0.089 | 0.062 | 0.280 |
| Calibration error | 0.163 | 0.112 | 0.114 | 0.093 | 0.097 | 0.226 |
| Spot-fire recall | 0.005 | 0.095 | 0.106 | 0.341 | 0.284 | 0.597 |
| Burning IoU | 0.063 | 0.169 | 0.170 | 0.179 | 0.167 | 0.000 |
| New area 60 min: Brier skill | 0.003 | 0.051 | 0.053 | 0.053 | 0.055 | 0.000 |
| New area 60 min: average precision | 0.090 | 0.139 | 0.140 | 0.152 | 0.148 | 0.061 |

## Gates (v5.3 minus comparison, mean and 95% range over fires)

| # | Gate | Result | Verdict |
|---|---|---|---|
| 1 | burning IoU vs v4 | +0.104 (+0.084 to +0.124) | pass |
| 2 | affected IoU vs v4 | +0.250 (+0.200 to +0.300) | pass |
| 3 | calibration vs v4 | -0.067 (-0.094 to -0.043) | pass |
| 4 | spot recall vs v4, precision not down 0.05 | +0.279 (+0.216 to +0.343); precision +0.017 (-0.017 to +0.062) | pass |
| 5 | **original**: barrier false alarms lower than v4 | +0.022 (+0.008 to +0.037) | **fail** (0.062 against 0.040; reported, replaced by 14 for qualification) |
| 6 | 60-min skill vs v4 | +0.053 (+0.038 to +0.068) | pass |
| 7 | one-process time at most 20 s | max 18.1 s, median 4.83 s | pass |
| 9 | affected IoU vs v5.1, low end > 0 | +0.094 (+0.062 to +0.127) | pass |
| 10 | affected IoU vs hot-union, low end > 0 | +0.125 (+0.090 to +0.161) | pass |
| 11 | 60-min AP vs v5.1 | +0.009 (-0.001 to +0.018) | pass |
| 12 | calibration vs v5.1 | -0.017 (-0.024 to -0.010) | pass |
| 13 | affected IoU vs v5.2, low end >= -0.03 | -0.026 (-0.038 to -0.014) | **fail** |
| 14 (B1) | barrier excess vs v5.2, mean <= 0 | -0.006 (-0.009 to -0.002) | pass |
| 15 | global false alarms vs v5.2 | -0.012 (-0.016 to -0.009) | pass |
| 16 | time below v5.2 | 18.1 s against 36.7 s | pass |

Against v5.2 also: precision +0.026 (+0.019 to +0.033), area error -0.552 (-1.730 to +0.060), spot recall -0.057 (-0.078 to -0.038), 60-min AP -0.004 (-0.016 to +0.006).

## Stress cases, mean affected IoU (6 fires each)

| Case | v4 | v5.2 | v5.3 | hot-union | v5.3 not below v4 |
|---|---|---|---|---|---|
| baseline | 0.204 | 0.638 | 0.605 | 0.506 | yes |
| silent_2h | 0.209 | 0.588 | 0.565 | 0.463 | yes |
| one_source | 0.130 | 0.351 | 0.341 | 0.341 | yes |
| late_packets | 0.214 | 0.574 | 0.569 | 0.465 | yes |
| conflicting_source | 0.307 | 0.634 | 0.584 | 0.480 | yes |
| clock_offset | 0.200 | 0.646 | 0.608 | 0.506 | yes |

Criterion 8: pass.

## 30/60-minute forecasting (development simulations, seeds 300-323; `V53_dev.json`, `V53_dev2.json`; not test data)

| Forecast from | 60 min AP | 60 min Brier skill | 30 min AP |
|---|---|---|---|
| v5.1 ensemble (estimated state) | 0.165 | 0.041 | 0.093 |
| v5.1 ensemble on the fused state | 0.168 | 0.043 | 0.095 |
| front velocity, estimated state | 0.142 | -0.21 | 0.076 |
| front velocity with wind factor, estimated state | 0.151 | -0.23 | 0.082 |
| front velocity, estimated state, **true** speed | 0.142 | -0.27 | 0.076 |
| blurred / shrunk front head | 0.148-0.149 | 0.04-0.05 | 0.079-0.080 |
| blend 70% ensemble, 30% front | 0.171 | 0.051 | 0.096 |
| v4 front velocity | 0.106 | -0.011 | 0.060 |
| front velocity, **true state** and true speed | **0.486** | **0.255** | 0.354 |

- **The forecasts are limited by where the front is believed to be, not by the speed model or the physics.** The same front-velocity head scores 0.49 AP from the true state and 0.14 from the estimate, and giving it the true speed does not help. No head beat the ensemble by more than noise (blend: +0.003 AP), so none was adopted; the 30/60-minute output of v5.3 is the v5.1 ensemble on the fused state (AP 0.148 on the test against 0.140 for v5.1 and 0.152 for v5.2: no material forecasting gain).
- Wind response: the wind-weighted head gained 0.009 AP over the isotropic one on the estimated state, 0.04 on the true state. Barrier handling: travel distances are over burnable ground only (tested).

## Sensor coverage, noise and revisit time, one factor at a time (dev seeds 100-105, steps 42 and 66, v5.3 state, `V53_coverage_noise.json`)

| Setting (others at base: 25% of cells, noise 0.04, every 6 steps) | v5.1 IoU | v5.3 state IoU | v5.3 recall | v5.3 precision |
|---|---|---|---|---|
| base | 0.429 | 0.703 | 0.785 | 0.867 |
| cover_0.05 | 0.298 | 0.374 | 0.414 | 0.887 |
| cover_0.1 | 0.412 | 0.544 | 0.597 | 0.872 |
| cover_0.5 | 0.463 | 0.789 | 0.922 | 0.844 |
| noise_0.0 | 0.441 | 0.706 | 0.786 | 0.871 |
| noise_0.1 | 0.466 | 0.714 | 0.796 | 0.870 |
| noise_0.2 | 0.596 | 0.716 | 0.868 | 0.798 |
| every_3 | 0.495 | 0.788 | 0.900 | 0.861 |
| every_12 | 0.407 | 0.556 | 0.598 | 0.889 |

- **Coverage** is the strongest lever: 5% of cells 0.37, 10% 0.54, 25% 0.70, 50% 0.79. **Revisit interval** next: every 3 steps 0.79, 6 steps 0.70, 12 steps 0.56.
- **Noise barely matters** in this setting: 0 to 0.2 changes IoU by 0.01 (0.706, 0.703, 0.714, 0.716). Earlier 'noise costs 0.09' compared actual sources with biased gain, glint and delay against clean values; those, not random noise, are the cost.
- These numbers are not a ceiling: they depend on the estimator, and the fixed hot threshold and the 2-hot-cell rule bind (precision 0.84-0.87, recall 0.92 at 50% coverage). The hot-union with perfect input reaches 0.999 (`DIAG_RESULTS.md`).

## What is limiting accuracy
1. **Where the front is** (sensor coverage and revisit time) sets both the state and the 30/60-minute forecast. 2. Model false alarms and the fixed hot rule, second. 3. Barrier leakage is small once expansion is barrier-respecting (barrier excess about 0). 4. Training data: none suitable exists; nothing was trained.

## Disclosures
The front-velocity heads and expansion variants were compared on development seeds 300-323; the test seeds were not used. The gate 13 threshold (0.03) was declared before the test. Gate 14 replaces original gate 5 for qualification on the owner's approval; the original result is reported above and fails. The hot-union baseline and v5.3 share SIM2's hot-reading convention.
Estimator seed noise is about 0.12 of IoU per fire (`DIAG_RESULTS.md`), so differences under about 0.03 between candidates on 40 fires are within noise: the failure of gate 13 (-0.026) is borderline in both directions.

## Decision
v5.3 is not qualified and not integrated (the research page and engine are unchanged). v5.2 remains the most accurate experimental state estimate but fails the time gate; v5.3 is the faster, more conservative one. Choosing between them, or loosening gate 13, is the owner's call, with fresh seeds (7000-7059, 7100-7129, 7200-7239, 8000-8007, 8100-8105 are used).
