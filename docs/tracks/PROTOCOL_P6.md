# P6: updates, uncertainty and fallback around V0. Declared before running, 21 Dec 2026, about 21:27 IST

Research only, development fires only, offline. No new model is selected and V0 is not retuned.

Tiers, decided from what had ARRIVED by the issue time:
1. **V0**: a perimeter at most 24 h old and weather (with gust and rain history) at most 3 h old, inside the range the model
   was fitted on.
2. **Distance only** (P3 disc, needs no weather): perimeter usable, weather missing, old or outside that range.
3. **Abstain**: no usable perimeter, a perimeter that shrank, or a model file whose checksum does not match.

Uncertainty, from out-of-fold scores: an 80% range of new area given the expected area, and the share of such cases that
grew at all. **Gate**, else it is printed as "not reliable": 80% range covers 72-88% of cases and at least 70% at every
horizon, both cross-fold and forward in time (calibrated on earlier years only); growth share has a lower Brier score
than the base rate in both.

Checks, all must pass: replaying each benchmark case from the log gives the same chances as the benchmark path (1e-6);
records arriving after the issue time change nothing; the three tiers trigger as above.

Reported, no gate: V0 with weather 6 h and 24 h old, with the perimeter one map old, and the distance-only tier.
Stale perimeter and weather are replayed from the archive; reanalysis weather is not a forecast or a live feed.
