# v5 M2: arrival-time estimator. Criteria declared before any experiment (22 Dec 2026, about 12:05 IST)

**Candidate v5** (`tools/arrival.py`): sequential Monte Carlo over arrival-time fields from a speed model with unknown
base speed, wind and slope response, a smooth speed-irregularity field, a variable burn duration, a start time, up to three
extra origins (spot fires), per-source clock offsets and per-source reading tables (source reliability). Terrain barriers
block travel. Compared with v3 (`ps1.front`) and v4 (`fire_state.estimate`).

**Independent simulator SIM2** (`tools/sim2.py`): a stochastic cellular automaton with wind, slope, three fuels with
different burn durations, embers, barriers with gaps, changing wind and moisture, two ignitions in some fires. Sensors
report continuous intensity, with coarse mixed pixels, a biased source, a clock offset, glint false alarms, blackouts,
delays, and ground stations that burn. It shares no code with v5, and its physics is not v5's travel-time model.
Development seeds 0-29 (printed only). **Test seeds 1000-1029, run once on frozen code.** Stress seeds 3000-3011 per case, once.
Checkpoints 18, 30, 42, 54, 66.

**Passes (test seeds, paired over fires, 95% ranges from resampling fires):**
1. burning IoU gain over v4: lower end above 0;
2. affected IoU gain over v4: lower end above 0;
3. affected calibration error (8 chance bins): mean not worse than v4's by more than 0.01;
4. spot-fire recall (true affected cells more than 8 cells from the main fire's region) gain over v4 above 0, affected precision not lower by more than 0.05;
5. barrier leak (share of cells behind a barrier that never burned, flagged affected): mean lower than v4's;
6. new-area Brier skill at 60 minutes, v5's ensemble run forward against v4 front velocity: lower end of the gain not below -0.01;
7. time: at most 20 s a checkpoint, one process, nothing else running (the first run timed eight fires side by side, which is not that);
8. in each stress case (blackout, biased source, clock offset, delays, one source only), mean affected IoU not below v4's.

All pass: v5 is **simulator-qualified**. That says nothing about real fires and does not replace v4. Real checks, not gated:
held-out-sensor AUC on organiser inputs (truth-free), and RxCADRE or FLAME when fetched.
Disclosures: the designer has seen CAL01 scores and v4 results; v5 and v4 are developed against my own simulators.

## Amendments before the test seeds (about 12:50, after development runs on seeds 0-29)
- New-area Brier skill is left out for a fire with no new cells (the first harness divided by about zero, giving values of
  -26,000). Same rule for every model.
- The time gate (7) is measured serially on 6 fires; parallel times are reported.
- v5's 60-minute forecast was overconfident on development seeds (skill -0.10). Set on seeds 12-23: speed shift spread 0.5
  after the issue time, front blur 3 cells, scale 0.7 (skill 0.078 against v4 front velocity 0.026 there).
- Reading tolerance (a reading may belong to a neighbouring cell), a staged search (global parameters first) and a probability
  table for reading rates were added after a first version collapsed to a tiny fire. All found on development seeds.
- Criterion 8's cases are `silent_2h`, `one_source`, `late_packets` (+8 steps), `conflicting_source` (inverted values),
  `clock_offset` (+4 steps on one source), run through `tools/m2_stress.py` on seeds 3000-3011.
