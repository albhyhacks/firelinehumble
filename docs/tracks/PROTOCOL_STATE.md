# Fire-state estimator v4: acceptance criteria, declared before any experiment (22 Dec)

**Exposure.** CAL01 scores and truth totals have been seen. Nothing here reads organiser truth, CAL01 is not scored again,
BLIND01/BLIND02 and the sealed Portuguese fires stay closed. Everything is judged on simulated fires.

**Candidate v4.** Each cell is unburned, burning or burned. Forward-backward over time; ignition chance from burning
neighbours; burnout at an unknown rate; only packets that had arrived, placed at the time they were observed; each
source's reading rates, the spread rate and the burnout rate estimated from those packets. No connectivity or hot-rate rule.

**Simulated fires** (`tools/synthetic_fires.py`): not produced by the estimator's own model (travel-time fire over patchy
fuel with wind shifts and barriers, per-cell burn times; four sensors with footprints, gaps, delays, false alarms, some
clustered; some spot fires). Its ranges were informed by organiser **inputs** only. Seeds 0-19 for development, seeds
1000-1039 run once on frozen code. Checkpoints 18, 30, 42, 54, 66.

**Compared with** v3 (`ps1.front`). Per fire, pooled over checkpoints, chance 0.5 or more; paired bootstrap over fires.

**v4 passes on the test seeds only if all hold:**
1. burning-now IoU gain: 95% range above 0;
2. affected IoU gain: lower end above -0.02;
3. mean relative error of affected area: smaller than v3's;
4. 60-minute new-area Brier skill from the distance model on each state: gain's lower end not below -0.01.

A pass means **better on simulations**, nothing about real fires. v4 stays experimental either way: the organiser default
and frozen v3 predictions are unchanged.

**Also reported, not gated:** precision, recall, the stress groups, 30-minute figures, and v4's own estimated spread rate
carried 30 and 60 minutes ahead (front velocity).
