# Diagnostics of the remaining accuracy bottleneck. Declared 22 Dec 2026, before the runs

No v5.2. v5 (`arrival.py`) and v5.1 (`arrival51.py`) are not modified; ablation switches live in a copy (`tools/diag_variants.py`,
defaults reproduce v5.1). Simulated world X, development seeds 100-123 only (used before; nothing here is a test, a gate or a
promotion, and no acceptance gate is changed). Evidence: `docs/v5/evidence/DIAG/`, code `tools/diag.py`.

1. **Random-seed variance.** Fires 100-111, steps 42 and 66, five estimator seeds each for v5 and v5.1. Reports: seed SD of affected IoU
   within a fire, share of total variance that is seed, SD of the paired v5.1-v5 difference, the IoU of the average over five seeds
   (what a bigger ensemble would give), and how many fires a 0.01 difference needs to be resolved.
2. **Sensor information limits.** Same fires and steps. (a) Coverage: share of truly affected cells with any arrived reading at or after
   their own arrival; (b) AUC of a single raw reading separating burning and burned cells from unburned ones; (c) v5.1 on four inputs:
   actual readings, actual coverage with noise-free true values, a dense noisy idealised sensor (25% of cells every 6 steps, no delay),
   a dense noise-free sensor. If the dense noise-free input stays far from IoU 1, the bottleneck is the model; if it jumps, it is information.
3. **Spot-fire errors.** Fires 100-123, steps 42 and 66, v5 and v5.1: per true spot component, was a hot reading ever near it after ignition,
   how much of it was found; and the predicted pieces that join no main fire and their overlap with truth.
4. **Ablations of v5.1.** Fires 100-111, steps 42 and 66, three seeds, same seeds across configurations (paired): full, no sign flag,
   no outlier floor, no barrier-aware tolerance, no cluster requirement, three spots instead of four, all five off. Flag/floor
   also under the inverted-source stress. Differences are reported against the seed noise measured in (1).
5. **Real sensor data.** Audit of what FireMan, IGNITE and Konza can tell about sensor modelling (`DIAG_REAL_SENSORS.md`).

Allowed conclusions: where information or the search limits the estimate, in this simulator. Not allowed: any statement about real
forecasting improvement.
