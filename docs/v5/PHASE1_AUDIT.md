# Phase 1 audit: FireMan, IGNITE, Konza (22 Dec 2026, clock 18:30-18:40 IST; two-hour run began 18:28)

Builds on `V51_DATA_AUDIT.md` and `DIAG_REAL_SENSORS.md`; checks repeated here are not redone.

| | FireMan-UAV-RGBT | IGNITE | Konza rasters |
|---|---|---|---|
| Licence | CC BY 4.0 (README, Zenodo) | CC BY 4.0 (README, Hugging Face) | **Not stated** on the data directory. The paper page returned 403 (not bypassed) |
| Integrity | Binary.zip 6,350,638,587 B, MD5 matches upstream | 20 files verified against upstream SHA-256 by Codex; the subset is 5 frames | 4 GeoTIFFs read; no checksum from upstream |
| Labels | fire / no-fire (folder name), boxes in YOLO form | per-frame mask of pixels at or above 80 C | fire arrival time, seconds, 0-3,290 |
| Thermal measurement | **None radiometric**: JPEG renderings | **Radiometric**, `C = DN*0.04-273.15`, saturates at 189.6 C | none |
| Time | none in the CSVs | per-frame timestamps, about 1 frame per second | one burn, relative seconds |
| Spatial | frame pixels, no map position | 640x512 camera view, not geo-referenced | about 2.8 m cells, UTM 14N or EPSG:4326 |
| Fire progression | no | no | one burn, **provenance unclear**: the same directory holds WRF-SFIRE model files (`namelist.fire`, `constrained_run`, `highfmc_free`, `lowfmc_free`), so the "arrival" rasters may be model output or interpolated spread lines, not observations. Unverified |
| Compatible with Fireline's 64x64, 100 m, 10-minute grid | no (detector data) | only as a sensor-reading model (values, saturation, background), not as maps | no for training; at most a front-shape check at 100 m after resampling, one incident |

**Which component each can improve**
- Fire-state estimation, sensor noise and reliability: IGNITE only, and only the reading model (saturation point, per-source background, a detection threshold). Cooling needs a full sequence, not in the subset.
- Spot-fire detection, wind response, barrier handling, 30/60-minute spread: **none**. No dataset has fire progression with sensor readings for more than one incident; M3 stays blocked (44 observed 60-minute cases from 30 fires; 50 incidents needed).
- Training: **none is justified**. IGNITE's 5 frames cannot train anything; FireMan has no temperature; Konza is one burn with unclear provenance and no stated licence. Any fitting this session therefore uses only simulated development data, and says so.
