# v5 design: state with several fronts, and hybrid spread (proposal; nothing built or trained)

The frozen release (tag `fireline-frozen`) is not changed.

## State: arrival time of fire over the burnable grid
- Latent: a few origins (place, start step) and each cell's arrival time and burn duration. Arrival is the shortest travel
  time from any origin over 8 neighbours, so **barriers block it** and ragged fronts are possible.
- Travel speed: a base rate x fuel x slope x wind, times a smooth random field (the irregularity v4 rounds off).
- New origins: proposed where hot readings persist beyond what any current front could reach, kept only if the likelihood
  gain pays for them (**several fronts, spot fires**).
- Readings: per-source hit, false and residual-heat rates, using the value itself and the quality hint, not only hot/not.
- Inference: particle filter over arrival fields, resampled at each checkpoint with only arrived packets. Output is the
  share of particles burning and affected: calibrated uncertainty comes from the same object.

## Spread: physical front, learned correction
- Forecast = run each particle's front 3 and 6 steps on, with the wind available at issue time.
- ML part: predict the log ratio of observed to physical rate of spread from wind, slope, fuel, recent front speed
  (boosted trees). Trained on PT-FireSprd intervals by incident. The physics keeps direction and barriers.
- Fallback: distance model; abstain when readings are too old or too few.

## Splits
By incident, never by cell or checkpoint; fires within 10 km and 7 days stay together. Development: PT-FireSprd
development fires (already examined many times). The 49 sealed Portuguese fires stay sealed until a candidate has passed
everything else and the owner approves. Organiser data: inputs only, never for fitting or tuning.

## Criteria, fixed now
Start training only with: state, at least 20 independent real fires with sub-30-minute truth (until then simulators only);
spread, at least 50 incidents with 60-minute pairs (met: 51) and, for any 30-minute claim, at least 30 with 30-minute pairs
(not met: 19).

| Stage | Passes if (paired over incidents, 95% range) | Against |
|---|---|---|
| State, simulated | burning IoU gain above 0; affected IoU not lower than -0.02; spot-fire recall above 0.3 | v4 |
| State, real (RxCADRE, if usable) | burning and affected IoU gain above 0; calibration error no worse | v4 |
| Spread 60 min | Brier skill gain above 0; IoU not lower; calibration error no worse | distance model and V0-lite |
| Spread 30 min | same, only if the 30-minute count is met | distance model |

The simulator for gates must differ from the estimator's own travel-time model (other spread rule, ragged fuel, correlated
sensor errors), since v5 is close to the present simulator and would otherwise be favoured.

## Order and rough size
1. Data checks above. 2. Simulator that differs. 3. Arrival-time particle filter. 4. Rate correction. 5. One sealed scoring.
