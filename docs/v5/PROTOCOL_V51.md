# v5.1: one focused improvement cycle. Declared 22 Dec 2026, before any v5.1 experiment

Approved scope: fix the failed M2 criteria of v5 (`docs/v5/M2_RESULTS.md`). v5 (`tools/arrival.py`), v4 and the frozen release are
not modified. Candidate: `tools/arrival51.py`. Simulated evidence only; no organiser truth, no sealed holdouts, no CAL01 rescoring.

**Profile first** (v5, seed 3, step 66, 6.8 s one process): 63% in `posterior` (field and likelihood), 25% numba dispatch and
Python overhead across 8,600 calls (three jitted calls each), 6% the prior in Python, the likelihood recomputed `exp()` of the burn
lengths per reading and neighbour. Changes: one fused jitted call, jitted prior, precomputed lengths.

**Changes, in priority order**
1. Source reliability: a per-source upside-down flag (prior 0.1, toggled by moves, reading tables refitted in the flag's orientation)
   and an outlier floor (3% of readings follow no pattern).
2. Barrier-aware likelihood: a reading may be explained by a neighbouring cell only if that cell is burnable.
3. Speed: as profiled above.
4. Spot fires: up to four extra origins, proposed at the centroid of two or more hot readings the particle does not explain.
5. Area error: only if the development runs show a bias that a prior change can fix; any change is declared below before test seeds.

**New simulator conditions "X"** (`sim2.COND`): faster fires, 1-4 barriers, smaller fuel patches, up to three ignitions, more embers
and long jumps, stronger winds, noisier and weaker sensors, longer delays, more blackouts (spread vigour 0.42, set on seeds 100-111
so that burned area at the last checkpoint is similar to the base world). The base world is unchanged and was not rerun.
Development seeds 100-123 (printed, may be reused). **Test seeds 5000-5029, once. Stress seeds 6000-6011 per case, once.**
Checkpoints 18, 30, 42, 54, 66. Metrics, truth and baselines as in `PROTOCOL_V5_M2.md`.

**Pass (test seeds; paired over fires; 95% ranges from resampling fires). Gates kept from M2, now against v4 on world X:**
1-6 as M2 (burning IoU, affected IoU lower end above 0; affected calibration not worse by 0.01; spot recall up with precision not down
0.05; barrier false alarms lower; 60-minute skill not below -0.01). 7: serial time at most 20 s a checkpoint, max over 6 fires.
8: in every stress case (silent_2h, one_source, late_packets, conflicting_source, clock_offset) mean affected IoU not below v4's.
**Added, against v5:** 9 affected IoU lower end not below -0.02; 10 affected area error lower (mean difference below 0);
11 spot recall not lower; 12 barrier false alarms lower (mean difference below 0).
All of 1-12 pass: v5.1 is **simulator-qualified on world X**, which is not real accuracy and does not replace v4.
Any miss: v5.1 stays experimental and the miss is reported. No change to code or criteria after test seeds are seen.

**Real data (not gated).** M3 stays blocked until 50 incidents with observed 60-minute pairs exist. Codex's FireMan, IGNITE and
Konza data are audited in `docs/v5/V51_DATA_AUDIT.md` as they appear; nothing is trained on them in this cycle.
