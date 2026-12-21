# Open data for fire-state estimation and 30/60-minute spread (checked 22 Dec 2026, about 01:10-01:20 IST)

**Verdict: not enough verified data to train v5. No training was started.** Nothing here has been used to fit or tune.

| Dataset | Files checked | Licence | Time step | Resolution | Truth | Sensor data | Use for 30/60 min |
|---|---|---|---|---|---|---|---|
| RxCADRE LWIR mosaics ([RDS-2016-0008](https://doi.org/10.2737/RDS-2016-0008)) | **no**: archive page answered 403; only the catalogue record was read | CC0 (Ag Data Commons record) | each aircraft overpass (interval not verified) | not verified | radiance images, 5 prescribed burns, one site | airborne long-wave infrared | best for state and short horizons, but 5 burns |
| GOFER v ([Zenodo 14642378](https://zenodo.org/records/14642378)) | yes, downloaded | CC BY 4.0 | 1 h | from GOES, about 2 km pixels | derived from satellite, not surveyed | none per reading | 60-minute front priors on very large fires only; no 100 m labels |
| NIROPS 2020-2024 compilation ([Mendeley](https://data.mendeley.com/datasets/95rj5d379g/2)) | **no**: downloads behind a browser check; file list read from its API | CC BY 4.0 (record) | described as daily | not verified | interpreted airborne infrared perimeters | none | none at 30/60 min |
| PyroStack ([Zenodo 20434804](https://zenodo.org/records/20434804)) | README and manifest; 31.7 GB of year files not fetched | CC BY 4.0 | 12 h (weather hourly) | spread 300 m | satellite-derived (FEDS) | fire radiative power per 12 h | none at 30/60 min |
| FireSpread_MedEU ([Zenodo 18200075](https://zenodo.org/records/18200075)) | yes, downloaded | CC BY 4.0 | about daily | satellite mapping | 649 mapped steps | none | none |
| PT-FireSprd v2 (already here) | yes | as before | irregular | mapped progressions, gridded 100 m | reconstructed perimeters | none | yes, the only usable spread labels |

Local copies of the two downloads: `datasets/raw/v5/` (not in git). GOFER: 28 California fires of 2019-2021, 20,301 hourly
rows, 4,673 with growth.

## Usable short-interval examples, without inventing any
PT-FireSprd development fires, pairs of mapped times: **35 pairs 25-35 minutes apart (19 fires), 301 pairs 50-70 minutes
apart (51 fires)**, none closer. These are upper bounds: eligibility also needs the burned area to be known at the later
time (`progression.exact`). This corrects the earlier statement that no data bears on 30 minutes: a little does, untested.

GOFER, NIROPS, PyroStack and MedEU must not be interpolated into 30/60-minute labels.

## Compatibility with our inputs
None of the new sets carries sensor readings like the organisers' packets. PT-FireSprd has no readings, so it cannot train
or test a state estimator. RxCADRE radiance could be thresholded and degraded into packet-like readings; that would be a
simulated sensor on a real fire, and must be called that.

## To get before training (owner's actions)
1. Download RDS-2016-0008 (and in-situ RDS-2016-0038) in a browser; check interval, resolution, georeferencing.
2. Download the NIROPS time series in a browser and check the acquisition-time field; only same-day pairs under 70 minutes
   apart would count.
3. Ask the organisers for sensor error rates and more labelled fires.
