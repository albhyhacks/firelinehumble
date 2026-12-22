# Real sensor data: what can genuinely improve sensor modelling (22 Dec 2026)

Audit of `datasets/raw/v5/` as it stands. Archives were only listed (`zipfile`, no extraction); images read with rasterio in isolated mode.

| Dataset | Verified | What it contains | Fire progression? | Sensor-model value |
|---|---|---|---|---|
| FireMan-UAV-RGBT | Binary.zip is 6,350,638,587 bytes and its MD5 equals the upstream value (67c5716b...). CC BY 4.0 | 15,004 JPEG frames (about 6,500 RGB-thermal pairs, 6,500 RGB, 2,070 thermal) with a fire / no-fire label from the folder name, from 4 controlled burns | No: no map position, no time, no perimeter | **Low.** The thermal frames are JPEG renderings, not radiometric, so there are no temperatures. At most a fire/no-fire detector error rate for an image classifier. It says nothing about the intensity tables v5 uses |
| IGNITE (20-file subset: 5 aligned frames, 4 sequences) | Hashes checked upstream by Codex. CC BY 4.0 | 640x512 radiometric thermal frames, `C = DN*0.04 - 273.15`, with an 80 C mask | No: a per-frame mask in camera view, not geo-referenced | **Medium, for the shape of a reading.** See below |
| Konza arrival rasters | 4 GeoTIFFs; licence not stated | Interpolated fire arrival time (0-3,290 s) for one burn | Interpolated, one incident | None for sensors; evaluation of a front model only |

## What the 5 IGNITE frames show (`evidence/DIAG/ignite_subset.json`)
- **Saturation.** The sensor tops out at 189.6 C. In the three frames with fire it holds 0.2%, 19% and 48% of pixels at that ceiling, so brightness stops carrying information above about 190 C. A reading table that treats a high value as "more intense" has nothing to learn there. SIM2 does not saturate: it should.
- **The background is warm and varies by sequence.** Median background pixel: 48, 58, 70 C in the three frames with fire; the 5th-95th range reaches 76 C. A fixed "hot" threshold would call warm ground fire. v5's reading bins are fixed in value, so each source's table must absorb its own background, which is exactly what the per-source tables are for; a per-source background level (a relative threshold) is the better-motivated parameter.
- **Coarse pixels keep fire detectable until the fire is a small part of the pixel.** Averaging to blocks of 4, 8 and 16 pixels, a 60 C block threshold finds fire in 100%, 97-100% and 83-100% of the blocks containing fire (the lowest, 83%, in the early-fire frame, with 71% when the fire fills under a quarter of the block). Block mean and fire fraction correlate 0.67-0.93.
- **Limits.** The mask is itself a threshold of these same pixels (80 C), so the detectability numbers are partly circular; five frames from four burns; one sensor; no time series in the subset, so **cooling after the fire passes is not measured**. The full sequences (26 GB) would give it.

## What can genuinely improve sensor modelling
1. Per-source background level and a saturation point in the reading model (supported by IGNITE: real).
2. Cooling curves after burn-out, which decide whether a burned cell can be told from an unburned one later. SIM2 assumes it cools to 0.05 within a few steps; the real curve is unmeasured here. Needs IGNITE time series (one sequence, a few GB, would do). This matters because the diagnostics show that the burned-versus-unburned signal is the weak one.
3. A detector error rate (misses, false alarms) from FireMan is possible only for an image classifier, not for the organiser's thermal readings.

Nothing here was used to fit, tune or select a model. None of it measures how well Fireline forecasts real fires.
