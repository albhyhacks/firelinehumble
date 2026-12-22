# v5, M1: data audit, acquisition and training plan (22 Dec 2026, about 11:50-12:00 IST)

Preserved: tag `fireline-frozen`, package `dist/fireline-c91f303.tar.gz`, v4 evidence under `docs/tracks/evidence/STATE/`.
Nothing was fitted. Metadata checked by `tools/m1_registry.py` (`evidence/M1/registry.json`); files were downloaded only where stated.

## 1. The finding that shapes everything
**No open dataset found pairs sensor readings with fire progression at 30/60-minute spacing for more than a handful of
fires.** Real progression truth at that spacing exists only in our Portuguese development fires (few cases) and in small
experimental burns. Everything finer than 12 hours that covers many wildfires is satellite-derived at 2 km or coarser.
So v5 must learn little from data and take much from physics, and its claims must be limited accordingly.

## 2. Candidates, checked
"Checked" means the record's file list and licence were read from the repository's own interface (R), the files were
downloaded and opened (D), or only a web page was read (W).

| Dataset | Check | Licence | Observation interval | Resolution | Truth quality | Sensor readings | Verdict |
|---|---|---|---|---|---|---|---|
| PT-FireSprd v2 (local) | D | as already cleared | irregular map times; 30 min and 1 h cases below | 100 m grid | reconstructed perimeters | none | **the only real 30/60-minute labels** |
| Torre do Pinhao controlled burn, [Zenodo 11453966](https://zenodo.org/records/11453966) | D (7 MB) | CC BY 4.0 | 170 polygon slices from one 15-minute UAV video | centimetre to metre | polygons drawn from video frames | RGB video only | one burn: a physics sanity test, no training |
| BurnedAreaUAV, [7944963](https://zenodo.org/records/7944963) | R | CC BY 4.0 | video frames of the same burn | frames | masks | RGB | same burn |
| FLAME 3, [IEEE Dataport](https://ieee-dataport.org/open-access/flame-3-radiometric-thermal-uav-imagery-wildfire-management) | W | CC BY (page) | overhead thermal every 3-5 s | centimetre | not progression labels; raw radiometric thermal TIFFs | **yes, thermal** | **fetch**: realistic sensor model and short-interval fronts, about 6 prescribed burns; needs a free account |
| RxCADRE LWIR mosaics, [RDS-2016-0008](https://doi.org/10.2737/RDS-2016-0008) | W (archive page 403) | CC0 | each aircraft pass (interval unverified) | unverified | radiance only, 5 burns, one site | **yes, long-wave infrared** | **fetch** in a browser, then audit |
| GOFER, [14642378](https://zenodo.org/records/14642378) | D (76 MB) | CC BY 4.0 | hourly, 20,301 rows, 28 fires | GOES, about 2 km | satellite-derived | no | weak 1-hour speed proxy only |
| Hourly US progression from GOES-16, [18309021](https://zenodo.org/records/18309021) | R (2.4 MB, factor table) | CC BY 4.0 | hourly | 2 km | satellite-derived | no | same use as GOFER |
| GOES-16/18 fire detection (open AWS bucket `noaa-goes16`, `ABI-L2-FDCC`) | R (listing) | US government, open | **12 scans an hour (5 min)** | about 2 km | detections, not truth | **yes** | thermal stream for a sensor model; no truth |
| NIROPS 2020-2024, [Mendeley 95rj5d379g](https://data.mendeley.com/datasets/95rj5d379g/2) | R (list only; downloads blocked by a browser check) | CC BY 4.0 (record) | daily; 12,705 observations, 737 fires | metre scale | interpreted airborne perimeters | no | too coarse for 30/60 min; fetch for same-day pairs |
| PyroStack, [20434804](https://zenodo.org/records/20434804) | R (31.7 GB not fetched) | CC BY 4.0 | 12 h | spread 300 m, fuel and weather 30-600 m | satellite-derived | FRP per 12 h | **no for 30/60**; good fuel and weather stack |
| FireSpread_MedEU, [18200075](https://zenodo.org/records/18200075) | D (3 MB) | CC BY 4.0 | about daily, 649 steps | satellite | mapped | no | no |
| North-west Europe VIIRS polygons, [7019770](https://zenodo.org/records/7019770) | R | CC BY 4.0 | overpass, about 12 h | 375 m | satellite | no | no |
| FEDS western US, [15261836](https://zenodo.org/records/15261836) | R | **CC BY-NC 4.0** | 12 h | 375 m | satellite | no | **excluded: non-commercial licence** |
| WildfireSpreadTS, [8006177](https://zenodo.org/records/8006177) | R | CC BY 4.0 | daily | 375 m | satellite | no | no |
| FIREX-AQ, MASTER airborne thermal (NASA) | W | NASA open | flights | metre scale | no progression product found | yes | unverified: check for perimeter products |
| Himawari-8 10-minute hotspots (Australia) | W | unverified | 10 min | 2 km | agency perimeters needed | yes | lead only, not checked |

## 3. Eligible real examples (no label invented)
`docs/v5/pt_eligible_cases.json`, from the project's own eligibility rule (burned area known for every cell at the
later time), 99 development fires:

| Horizon | Cases | Fires | Cases with new growth | Fires with growth |
|---|---|---|---|---|
| 30 min | 73 | 61 | **16** | **12** |
| 60 min | 100 | 65 | 43 | 29 |

Raw map pairs are more (35 at 25-35 min, 301 at 50-70 min), but only these are eligible. **16 growth cases cannot train or
qualify a 30-minute model.** The 49 sealed fires have not been counted (it reads their truth).

## 4. Label levels (never mixed)
- **A, real:** PT-FireSprd eligible cases; RxCADRE and FLAME 3 if fetched. May train and test forecasts.
- **B, proxy:** GOFER and its US extension. Satellite-derived hourly speeds, 2 km. May set a prior for hourly speed scale
  and check it; never counted as ground truth, never used for IoU claims.
- **C, simulated:** for state-estimator gates only. Never a forecast claim.
- **Not allowed:** interpolating coarse maps into 30/60-minute labels; organiser outputs of any kind.

## 5. What "90%" can mean
Overall pixel accuracy is meaningless here (the unburned background is more than 90% of cells). Reported instead: IoU,
precision and recall of the new-burned area, and of the burning and affected state. Evidence so far:

| Quantity | Best so far | Source |
|---|---|---|
| New area, 60 min, real fires | IoU 0.12, precision 0.19, recall 0.41 (V0) | PT, 100 cases |
| New area from the true present state | IoU up to 0.40 | CAL01, exposed, one fire |
| Affected area, simulated | IoU 0.74 (typical 0.80) | v4, 40 simulated fires |
| Burning cells, simulated | IoU 0.26 | v4 |

**Nothing supports 90% IoU for new-area forecasts**: spread over 30-60 minutes is partly chance, and the data to measure it
are few. The honest north star is a path, with each step needing its own evidence:

| Step | Target | Where measured |
|---|---|---|
| T1 | each candidate beats the baselines, 95% range above 0 | PT incidents, grouped |
| T2 | affected-state IoU 0.90 and burning-state IoU 0.60 with good sensors | independent simulator, later RxCADRE or FLAME |
| T3 | new area at 60 min: IoU 0.30, precision 0.50, recall 0.50 | independent real fires |
| T4 | the same at 30 min | needs at least 30 growth fires first |
| T5 | 0.90 on the new area | not claimed; reported as the remaining gap |

## 6. Acquisition plan
| Action | Who | Why |
|---|---|---|
| Download RDS-2016-0008 and RDS-2016-0038 (in-situ) in a browser, put in `datasets/raw/v5/` | you | the best real thermal sensor and front data |
| Create a free IEEE Dataport account, download FLAME 3 (thermal nadir set) | you | thermal sensor readings of fronts every 3-5 s |
| Download NIROPS `NIROPS_2020_2024_R1_R6.zip` in a browser | you | same-day pairs; check the time field |
| Ask the organisers: sensor rates, burn duration, whether CAL01 truth may be fitted | you | sensor model; blocks nothing now |
| Sample GOES FDC scans for GOFER fire dates (anonymous bucket) | me, once needed | real 5-minute thermal stream for a sensor model |
| Audit each download: intervals, georeference, time stamps, licence file; count eligible examples | me, on arrival | Level A or B decision |
| Check FIREX-AQ and Himawari leads | me | only if the above give too little |

## 7. Plan by module (independent where possible)
**M2, estimator (no data needed to start).** Arrival-time particle filter with several origins, barriers, source rates.
Gate on a **new simulator whose spread rule differs** from the estimator's (cellular automaton with spotting and ragged
fuel; correlated sensor errors; delays), against v4. Truth-free real check on organiser inputs (held-out sensor AUC). When
RxCADRE or FLAME arrive, a real check: radiance thresholded into packet-like readings, scored against its own fronts.

**M3, hybrid spread.** Physical front (the M2 arrival field run forward) times a **learned rate correction with at most 5
parameters** (wind alignment, slope, fuel class, recent front speed) fitted on Level A cases: 100 one-hour cases, so no
boosted trees. 30 minutes only as the same model applied at half the horizon, labelled unvalidated until 30 growth fires
exist. GOFER may set the prior for the speed scale only.

**M4, comparison.** Grouped by incident and by place (municipality and year together), then temporal: fit on fires up to
2021 (about 56), test on 2022-2024 (about 39). Candidates: distance model, V0-lite, v4 + front velocity, v5 physical,
v5 hybrid. Metrics: IoU, precision, recall at one threshold fixed on the fitting fires; Brier skill; calibration; area
error; 30 and 60 minutes separate. Predeclared in `PROTOCOL_V5.md` before any fit.

**M5, independent qualification.** Development fires have been examined many times, so they cannot qualify anything. The
independent sets are: the **49 sealed Portuguese fires, scored once, with your approval**, a candidate frozen first; and
any RxCADRE or FLAME burns held back from all fitting. Organiser BLIND data stay unscored unless the organisers allow it.

## 8. Risks
- 16 growth cases at 30 minutes: that horizon may stay unqualified.
- Prescribed burns differ from wildfires (set ignition lines, small area): sensor checks, not spread checks.
- The new simulator is still our own: it cannot prove real accuracy.
- Satellite proxies share the 2 km blur of what they measure.
