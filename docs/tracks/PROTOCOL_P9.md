# P9: static-layer leakage and serving compatibility of the ignition model. Declared before running, 21 Dec 2026, about 22:25 IST

Found by reading: greenness is from February-March 2019-2021, land cover (fuel shares, density, built_2km, crop_1km,
tree_1km) from 2021 and roads (road_m) from 2026. Backtest years before those dates saw later layers. In serving today
all are in the past. Terrain predates every year.

- **A1**, the corrected model: the P5 forest on day-before weather, terrain, calendar and fire history only. No
  land-cover, greenness or road feature. No other setting is tried.
- Compared, on each year 2017-2023 scored by earlier years: A0 (P5), history only, and the old simple model on
  day-before weather. 2024-2025 are not scored again.
- **Qualifies** for research serving if its pooled average precision gain over history only and over the old simple model
  both have 95% ranges above 0. It is chosen over A0 if it also loses no more than 0.01 average precision to A0, both on
  2017-2023 and on 2022-2023. Else A0 is served and its static layers are called causal from 2022 only.
- Also measured: how many past "first detections" would differ if fires were grouped using only detections up to then.
- Serving checks: feature names and order match; the Ooty inputs rebuild from the daily weather for every cell; the new
  inputs carry the day before's weather; the live simulator wind is not substituted for it.
- New files only. `data/ignition_region.joblib` and `data/ooty_fire.npz` stay as they are.
