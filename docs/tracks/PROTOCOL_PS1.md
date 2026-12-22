# Organiser data (PS1, wind shift): one method, declared before reading the calibration truth. 21 Dec 2026, about 22:55 IST

The package has no task statement or output format. Assumed: at each checkpoint of `checkpoints.csv`, from packets that
had ARRIVED by the cutoff step, give for every cell the chance it is burning now, has been affected, and is newly affected
3 and 6 steps later, in the columns of `calibration_truth.csv`.

- Cleaning: repeated packet ids dropped; `-999`, blanks and impossible values are missing (thermal outside 0-100 pct or
  0-1 fraction, wind over 60 m/s, direction outside 0-360, humidity outside 0-100); km/h and feet converted; repeated
  terrain cells dropped; missing density or moisture = median of that land cover; rock does not burn.
- Geometry: cell number = row x 64 + column, x east, **y assumed north**. Reported also with y south; not switched.
- What burns now: logistic regression (C=1) on each cell's arrived thermal readings, fitted on CAL01 and scored
  leaving one checkpoint out. The checkpoints are one fire, so this is optimistic.
- Spread: logistic regression (C=1) from `historical_transitions.csv` only, run cell to neighbour for 3 and 6 steps,
  with the wind of the last 6 arrived steps held constant.
- Compared with: no new spread, and the same spreading with one fixed chance (the historical rate, no terrain or wind).
- One run, no settings tried. BLIND01 and BLIND02 have no truth here and are only forecast.
- Organiser files are not committed. Not scored by us: anything about crews or resources, which needs the task statement.

## Addendum, about 22:57, written AFTER the first result (`evidence/PS1/results_first.json`)

The declared spread forecast was worse than predicting no spread (about six times too many new cells). One correction, no
other: for each horizon, `logit(p') = a + b * logit(p)` fitted on CAL01, scored leaving one checkpoint out. It can fix the
level of the chances, not which cells rank high. Its scores are post-hoc; the first result stands as the declared one.
The submitted file uses the corrected chances; the uncorrected ones are kept beside it.
