# v5.3: cheaper, barrier-respecting evidence layer; forecast heads compared. Declared 22 Dec 2026 about 19:35 IST (deadline 20:28, timer not reset)

v5.2 and all evidence are preserved. **Candidate v5.3** (`tools/arrival53.py`), over v5.1 (unchanged):
- **Cost:** one v5.1 run with 48 particles; a second run only if the first took under 6 s (bounded adaptive), keep the better fit.
- **Evidence:** hot cells (flip-aware) accepted as in v5.2 (2 or more hot cells in a 7x7 window and near the model's own fire, or 4 or more
  anywhere: spot fires are detected independently of the model) get probability 0.9; **expansion is terrain- and barrier-respecting:**
  one step in the four directions over burnable ground only (no diagonal squeezing past a barrier corner), probability 0.6.
- **Forecast:** development runs (below) did not favour a front-velocity head, so the 30/60-minute head stays the v5.1 ensemble scaled by the fused state.

**Development evidence (seeds 300-323 world X, printed in `evidence/V53_dev.json`, `V53_dev2.json`):** state IoU v5.1 0.474; unrestricted 8-neighbour
dilation 0.557 (false alarms 0.057, barrier-zone excess 0.016); four-direction expansion 0.549 (0.047, 0.012); core only 0.510.
Forecast, 60 minutes, average precision / Brier skill: v5.1 ensemble 0.165 / 0.041; fused ensemble 0.168 / 0.043; front velocity on the estimated
state 0.142 / -0.21; **front velocity on the true state 0.486 / 0.255**; estimated state with the true speed 0.142 / -0.27; blends and blurred fronts
0.148-0.171 / 0.04-0.05. Reading: the forecast is limited by how well the front is located, not by the speed model or the physics, and no head here is materially better.

**New barrier-specific measures (approved), measured on every model, per fire, never-yet-burned burnable cells:**
global false-alarm rate; **barrier excess** = false-alarm rate within a 7x7 window of a barrier minus the rate elsewhere; precision; area error.

**Tests, each once on frozen code.** World X seeds 7200-7239 (40 fires); stress seeds 8100-8105 (6 fires, 6 cases). Models v4, v5, v5.1, v5.2, v5.3, hot-union.
Checkpoints 18, 30, 42, 54, 66. **Gates:** the existing 1-4, 6, 7, 9-12 unchanged (against v4, v5.1 and the hot-union baseline, as in `PROTOCOL_V52.md`;
7 is one-process time at most 20 s over the first six fires); 8: stress affected IoU not below v4 in all cases.
**Original gate 5** (barrier false alarms lower than v4) is **reported and will fail**; for qualification it is replaced, with the owner's approval, by
**B1**: barrier excess of v5.3 not above v5.2's (mean paired difference at most 0). Added: 13 affected IoU not below v5.2's by more than 0.03 (lower end);
15 global false alarms not above v5.2's; 16 serial time below v5.2's 36.7 s.
All pass: v5.3 is **simulator-qualified under the replaced gate**, meaning only that, and it enters nothing until the owner accepts the gate swap;
integration at most as an experimental comparison panel. 90% is not claimed.

**Controlled coverage and noise experiments** (`tools/diag_cov.py`, dev seeds 100-105, each factor alone): `evidence/V53_coverage_noise.json`; reported, not gated.
