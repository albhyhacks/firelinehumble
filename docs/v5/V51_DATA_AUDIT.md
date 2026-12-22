# v5.1 audit of the alternative datasets acquired by Codex (22 Dec 2026, 13:50 IST)

Files only listed or read as metadata; archives were not executed or extracted. Original RxCADRE, FLAME 3 and NIROPS requests are
stopped, as instructed. FireMan is still downloading (4.5 of 6.35 GB), so nothing in it has been verified.

| Dataset | What it is | Licence | Fire-progression truth? | Sensor readings? | Use for Fireline |
|---|---|---|---|---|---|
| FireMan-UAV-RGBT (Zenodo 12773422) | RGB and thermal drone video of 4 boreal controlled burns (Finland, 2022-23), fire/smoke boxes | CC BY 4.0 | No: detection boxes per frame, no perimeters or arrival times | Thermal video, radiometric calibration not confirmed | Detector/sensor-reliability work only. Not M3 training data. Incomplete download: unverified |
| IGNITE (Hugging Face) | 4 prescribed-fire sequences, radiometric 640x512 thermal TIFFs (`C = DN*0.04-273.15`) with RGB and an 80 C mask, 1,854 aligned frames; 20-file subset held, rest not fetched | CC BY 4.0 | No arrival or perimeter: only a per-frame 80 C mask. Camera view, not geo-referenced to a map | Yes: calibrated temperatures with timestamps | Could calibrate a thermal-reading table (what a 80 C pixel looks like vs fire) and test timestamp handling. Not 30/60-minute ground truth; 4 incidents |
| Konza arrival rasters (SJSU; MDPI Fire 9(5):179) | 4 GeoTIFFs of fire arrival time (0-3,290 s, about 55 min) for one prescribed burn, cells about 2.8 m, as IDW and natural-neighbour interpolations, with and without spread lines; two in UTM 14N, one in EPSG:4326 (35% no-data) | Not stated: reuse terms unverified | Interpolated arrival surface from observed spread lines: label level B (proxy), not observed 30/60-minute pairs | Not in the files | Can test the travel-time front model on a real burn, evaluation only until the licence is known. One incident: far below the 50-incident M3 gate |

**Verdict.** None of the three supplies observed 30/60-minute progression for 50 incidents paired with thermal readings. M3 stays
blocked: observed 60-minute pairs remain 44 cases from 30 fires (`docs/v5/CENSORING.md`); 30-minute growth 16 cases from 12 fires.
Konza and IGNITE are small independent real checks for later (arrival-model shape; thermal table), labelled as such. Nothing here
was used to fit or tune v5.1. When FireMan completes: verify the MD5 `67c5716b14e4f22ee2a02a6705893457`, then re-audit.
