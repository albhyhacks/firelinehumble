# Next-interval benchmark (P2): rules written before any model was scored on it

21 Dec 2026. Data: `tools/build_progressions.py` (PT-FireSprd v2.0, 145 fires with two or more mapped times). Sealed fires
(`holdout.json`) are not loaded by development code.

**Task.** At issue time t (a mapped time) the forecaster gets the cells burned by t and when, the static layers, and weather
up to t. It gives each cell the chance of having burned by the next mapped time t+h. Intervals with h over 24 h are left out.

**What this does not cover.** Every interval ends in a mapped spread, so "the fire will not move" is never tested. Maps were
rebuilt after the fires, so delivery delay is unknown. Fires were being fought. ERA5 is reanalysis and arrives days later.
Portugal only. All of it is replay evidence, not operational skill.

**Weather.** Primary: `issue` mode, wind and air as at t, held over the interval. Secondary, reported apart and never used to
pick a model: `perfect` mode, ERA5 over the interval.

**Scored cells.** Not burned by t, burn time not unknown, and within 500 m + 3000 m per hour of h from a burned cell, at most 10 km (the maps reach 10 km past the final fire, so
their edges say nothing inside the zone). Newly
burned cells outside this zone count as misses in IoU and recall.

**Scores.** Per interval, averaged per fire, then over fires, so long fires do not dominate. 95% ranges redraw whole groups.
- IoU of newly burned cells. Each model's threshold is picked on its training folds (most mean IoU), the same for all.
- Brier skill over "no growth" (1 - Brier / Brier of zeros); average precision.
- Expected new area (sum of chances) against mapped: median ratio, and median absolute log ratio.
- Arrival-time error is left for later: maps give intervals, not arrival times.

**Splits.** Fires sharing a start date (within 1 day) or with maps within 10 km of each other form a group. Five folds of
whole groups. Temporal check: fit on fires to 2021, score development fires of 2022 on.

**Models.** No growth; disc (fitted rate); wind ellipse (fitted rate and wind stretch); persistence (the fire's own last
growth rate); the frozen engine; the engine with fitted speed and chance scales; gradient-boosted cell model. Settings are
picked on training folds only.

**GO for a candidate to replace the best simple baseline** (the best of the first four on the same folds):
1. paired IoU gain, 95% range above 0, and paired Brier-skill gain, 95% range above 0;
2. median expected-area ratio within 0.67 to 1.5;
3. both gains keep their sign in the temporal check;
4. one interval forecast in under 5 s on this laptop (8 cores), p95.

**Holdout.** Only after a candidate is frozen in a commit: scored once on the sealed fires. Training then excludes development
fires that started within 1 day of, and lie within 50 km of, any sealed fire.

**Budget.** 5 GB disk, 5 GB download, this laptop; at most 2 h wall clock per benchmark run; at most 12 engine settings and
6 boosted-tree settings. No paid or credentialed service.

## Addendum A7b (written after A7's results, before any of this ran)

A7 gave: trees over the best simple baseline (wind ellipse) IoU +0.035, Brier skill +0.128. Its flaws: one group holds 68
of the 99 fires, and chances above 0.35 are too high. Before the holdout, four tree variants on the same nested folds:
- V0: A7 trees. V1: V0 plus spread-direction, upwind-distance, path-terrain and fire-weather features.
- V2: V1 with 63 leaves and 300 rounds. V3: V1 with isotonic recalibration fitted on inner out-of-fold forecasts.
**Adopt** the variant with the best Brier skill if its paired gain over V0 has a 95% range above 0 and its IoU is not lower;
otherwise V0.
**Sensitivity, never used to choose:** leave-one-year-out for the adopted model and the wind ellipse (IoU at threshold 0.15,
ranges redrawing start dates).
