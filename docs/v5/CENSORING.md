# Censoring audit (22 Dec 2026), before any M3 training

`tools/censoring.py` -> `docs/v5/evidence/CENSOR/censoring.json`. Saved scores only; nothing fitted.

A forecast case is **observed** when its window ends no later than the fire's last mapped time. Otherwise it is
**censored**: growth after the last map was never observed, and a "no growth" label is an assumption.

| Horizon | Eligible | Observed | Censored | Censored, growth already seen | Observed with growth | Fires observed / with growth |
|---|---|---|---|---|---|---|
| 30 min (new count, same rule) | 73 | 20 | 53 | not scored | 16 | 16 / 12 |
| 60 min | 100 | 44 | 56 | 3 | 40 | 30 / 26 |
| 3 h | 123 | 37 | 86 | 33 | 35 | 26 / 25 |
| 6 h | 139 | 22 | 117 | 64 | 20 | 11 / 11 |
| 12 h | 209 | 33 | 176 | 123 | 32 | 18 / 18 |

Of the 100 one-hour cases only 4 have an observed "no growth". The earlier **quiet-case** statements, and every Brier skill
in P3, P4, H1 and the V0-lite gate, mixed observed and assumed labels. IoU, precision, recall and AP use growth cases only
and move little. Brier skill moves a lot:

| 60 min, 44 observed cases | IoU | Brier skill | AP | (all 100: IoU / skill / AP) |
|---|---|---|---|---|
| V0 | 0.133 | 0.096 | 0.346 | 0.122 / 0.062 / 0.330 |
| Wind ellipse | 0.112 | 0.034 | 0.272 | 0.109 / -0.382 / 0.270 |
| Persistence | 0.079 | 0.045 | 0.162 | 0.071 / 0.039 / 0.150 |
| Distance only | 0.093 | 0.040 | 0.190 | 0.095 / 0.008 / 0.193 |
| Engine | 0.107 | -0.092 | 0.092 | 0.119 / -0.385 / 0.107 |

The ranking of V0 first stands; the engine and wind ellipse lost their large negative skill mostly to assumed-quiet cases.

## Rules from now on
1. **Training and primary evaluation use observed cases only.** Censored cases are not negatives.
2. A censored case with growth already seen is a lower bound: it may check that a model calls those cells, never that it
   did not over-call.
3. Every table states observed or all.
4. The V0-lite gate was judged on all cases; its verdict is not restated until re-run on observed cases (not done).
5. **M3 data gate (M1 plan: at least 50 incidents with 60-minute pairs): not met.** 30 observed fires, 26 with growth.
   Observed 30-minute cases: 16 growth cases from 12 fires. So no learned rate correction is trained: the physical front is
   evaluated as it stands.
