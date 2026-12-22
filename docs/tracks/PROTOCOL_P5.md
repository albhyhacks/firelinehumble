# P5: leakage-free ignition risk (Nilgiris). Declared before running, 21 Dec 2026, about 21:25 IST

The shipped model (`data/ignition_region.joblib`) learns from the weather of the detection day itself (I08). That is not
known when a day starts. Every weather feature here is replaced by the day before's (rebuilt as in `evidence/B1/audit.py`).

- Data: `data/nilgiris/ignition_region.npz`, no download. Labels are VIIRS detections; a cell without one is not proven safe.
- Development: each year 2017-2023 scored by a model of earlier years. These years have been used for model choice before.
- Reference (leaky, not eligible): shipped forest on detection-day weather.
- Baseline A0: the same forest on day-before weather.
- Candidates, all on day-before weather, no other settings tried: K1 boosted trees; K2 mean of forest and boosted;
  K3 mean of forest, boosted and logistic regression.
- Gate (all, against A0): pooled average precision gain, 95% range (whole weeks redrawn) above 0; average precision higher
  in at least 5 of 7 years; mean same-day AUC not lower. Several pass: highest mean average precision. None: A0.
- Calibration (reported, not a gate): for 2020-2023, the line to real chances is fitted on out-of-year predictions of
  earlier years only; report predicted over detected, log loss and Brier, for the reference and the chosen model.
- Sensitivity (reported): A0 without `greenness`, a layer made from 2019-2021 images and so later than some scored years.
- 2024-2025: scored once, after the choice, for the reference and the chosen model. They were scored once before for the
  shipped model (`runs/ignition_region.json`), so this is a second look, not an untouched test. No decision changes after it.
- The product model and file stay as they are unless the owner asks for the swap.
- One run. A rerun only for a code fault, and said so.
