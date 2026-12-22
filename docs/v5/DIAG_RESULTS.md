# Diagnostics of the remaining accuracy bottleneck (22 Dec 2026)

Protocol: `DIAG_PROTOCOL.md`. Code: `tools/diag.py`, `tools/diag_variants.py` (a copy of v5.1 with switches; v5 and v5.1 untouched).
Simulated world X, development seeds 100-123 (reused; nothing gated, tuned or promoted; no acceptance gate changed). Evidence: `evidence/DIAG/`.
**None of this is real-world accuracy.**

## Headline
**The main limit is the estimator's model and search, not the sensors.** With every cell read every 2 steps with no noise, v5.1 still
scores affected IoU 0.57, while the trivial rule "a cell is affected if any reading ever showed it hot" scores **0.999** on the same input.
On the actual, sparse readings that trivial rule (hot cells dilated by 2 cells, an untuned choice, three variants shown) scores 0.45 against v5.1's 0.47 on the same fires: **most of v5.1's and v5's advantage over v4 on this simulator may come from filling gaps around hot readings**, not from the arrival-time model. v5.1 gives up direct evidence that a simple rule keeps.

## 1. Random-seed variance (12 fires x steps 42, 66; 5 seeds; `variance_summary.json`)
| | v5 | v5.1 |
|---|---|---|
| Mean affected IoU | 0.456 | 0.438 |
| Seed SD within one fire | 0.125 | 0.119 |
| Median seed range within a fire | 0.147 | 0.132 |
| Seed share of all IoU variance | 32% | 31% |
| Runs below half the fire's median IoU (collapses) | 2 of 120 | 5 of 120 |
| Largest seed range in one fire | 0.86 (IoU 0.12 to 0.98) | 0.60 |

- v5.1 minus v5: mean -0.018, 95% range -0.061 to +0.023 over 24 fire-steps. The SD of that difference across fire-steps is 0.106, so **about 430 fire-steps would be needed to resolve a 0.01 difference**. The M2 and v5.1 test sets (30 fires) can only resolve differences of roughly 0.04.
- Averaging five runs' probabilities and thresholding did not help (0.446 and 0.450 against 0.458 and 0.462 single runs).
- A fire can be recovered to IoU 0.98 by one seed and 0.12 by another: the posterior is multimodal.

## 2. Does the model's own fit identify the good run? (`select_summary.json`, 24 fires x 2 steps x 5 seeds, v5.1)
Within a fire, the run's mean log-likelihood correlates +0.72 with its IoU (positive in 90% of fire-steps). Picking the run with the best fit (never using truth): **0.494 against 0.438 for a single run**; the oracle best-of-5 is 0.528. So about 0.056 of IoU is search noise recoverable from the model's own score, at five times the compute. It also means the search, not the likelihood, is what fails in these cases. Typical predicted area is 0.64 of the true area (median): it underestimates.

## 3. Sensor information limits (`information_summary.json`, 12 fires x 2 steps)
- **Coverage.** Only 41% of truly affected cells ever had a reading at or after their own arrival; 67% had any reading by the checkpoint; 55% of all cells were read at all.
- **One reading's information.** AUC for a burning cell against unburned: 0.95. For a **burned** cell (cooled) against unburned: **0.63**. A burned cell leaves almost no trace in a single later reading; the past must be inferred from earlier hot readings of that cell or its neighbours.
- **v5.1 on four inputs (mean affected IoU):** actual readings 0.416; actual coverage with noise-free true values 0.507; dense noisy (25% of cells every 6 steps, no delay) 0.400; dense noise-free 0.392. So removing noise helps by 0.09 on real coverage, but **dense coverage does not help the estimator** (0.39-0.40).
- **Ceiling** (every cell every 2 steps, noise-free; 8 fires, step 42): v5 0.578, v5.1 0.568, burning IoU 0.35-0.37, recall 0.64-0.67, precision 0.82-0.86. The union of hot readings on this input scores 0.999.
  Information is complete here and the estimator reaches only 0.57: the limit is the model (arrival-time fronts, the 5-cell reading tolerance, the near-identical burned and unburned tables, a smooth irregularity field) and the search.

## 4. Spot fires (`spots_summary.json`, 24 fires x 2 steps, 169 true spot components)
- Spot components are small: median 6 cells, half 5 cells or fewer.
- **Only 31% had a hot reading near them after ignition**, so 69% were unobserved: no estimator could find them.
- Where a hot reading existed: v5 found 11% of components (at least 30% of the cells), v5.1 **6%**. Size 5 cells or fewer: 0% and 1%.
- Predicted disconnected pieces: v5 35, v5.1 44; almost all overlap truth (false pieces 1 each), but they are fragments of the main fire cut by thresholding, not found spots. The problem is recall, not false alarms. v5.1's "two hot readings" rule makes recall worse, as the test showed.

## 5. Contribution of each v5.1 change (12 fires x 2 steps x 3 seeds, paired; `ablate_summary.json`). Mean affected IoU, full 0.472.
| Change removed | IoU after removal | Change (95% range) | Read as |
|---|---|---|---|
| sign flag | 0.429 | -0.042 (-0.082 to -0.004) | the flag **helps** in a clean world too; reason not established |
| outlier floor | 0.493 | +0.021 (0.000 to +0.045); false alarms +0.025 | floor trades 0.02 of IoU for fewer false alarms |
| barrier-aware tolerance | 0.470 | -0.002 (-0.029 to +0.024) | no measurable effect |
| two-reading cluster rule | 0.482 | +0.010 (-0.009 to +0.027); burning IoU +0.014 (significant) | the rule slightly hurts |
| fourth spot slot | 0.460 | -0.012 (-0.036 to +0.006) | no clear effect |
| all five | 0.494 | +0.022 (-0.020 to +0.061) | **the combination of v5.1's changes is not better than none** |

Under the inverted-source stress (3 configurations): full 0.311; without the flag **0.512** (area error 2.8, false alarm rate 0.37: it over-predicts and IoU rewards that when the fire is large); without the floor 0.366.
So **IoU alone is a misleading summary here**: over-prediction raises IoU when the fire fills much of the map. The stress comparison in `V51_RESULTS.md` should be read with this caveat, and the flag's benefit under inversion is not shown by this ablation (the flag was found in single fires, but not consistently across runs).

## 6. Real sensors
`DIAG_REAL_SENSORS.md`: FireMan verified (MD5 match) but it is JPEG detection data, no temperatures or map positions; IGNITE shows sensor saturation at 189.6 C, warm varying backgrounds (48-70 C median), robust detection down to coarse pixels; cooling is unmeasured.

## What this implies (no v5.2 started)
1. Direct evidence should enter the estimate: the estimator that uses the hot readings directly and a model only for the gaps (and for the future) has headroom of at least 0.4 IoU under complete information and an unknown amount under sparse readings.
2. The search needs a cheaper way to find the good mode (fit-based selection gave +0.056).
3. Spot fires: two thirds are unobserved; the rest are found at 6-11%; a dedicated detector on unexplained hot clusters, with no cluster requirement, is the lever, and its ceiling is bounded by observation.
4. Future tests need at least about 100 fires per comparison, and repeated seeds per fire, to resolve differences of 0.02.
5. Add a trivial hot-union baseline to every comparison, and report area error beside IoU.

## Disclosures
Development seeds only; repeated use of seeds 100-123. The hot-union baseline was run once with three declared variants (raw, de-speckled, dilated 2). Ceiling and selection runs were added after the first results (the information result motivated them). Fire-steps are correlated within a fire. The estimators and simulator were written by the same designer.
