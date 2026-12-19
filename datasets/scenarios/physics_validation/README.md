# Physics and historical validation

Test how closely simulator and model rollouts reproduce independently reconstructed fire growth at the support of each historical record. [D01 PT-FireSprd](pt_firesprd.md) provides perimeter and behaviour comparisons. [D02 Canadian Fire Spread](canadian_fire_spread.md) is conditional for daily arrival checks. [A01 organizer records](../../common/organizer_datasets.md) take precedence for local events. [A02 DEM](../../common/copernicus_dem.md), [A03 WorldCover](../../common/esa_worldcover.md) and [A04 ERA5](../../common/era5.md) support matching domains and forcing if local inputs are absent.

| Proposed validation family | Common datasets | Task-specific data |
| --- | --- | --- |
| Time-window growth and direction | A01, A02, A04 | D01 and [C03](../fire_propagation/fireline_synthetic_dataset.md) rollouts |
| Daily burn progression | A01, A04, A03 | D02, subject to file and lineage checks |
| Sparse snapshot and final area agreement | [A07 FIRMS](../../common/nasa_firms.md) context and A01 | D01; optional [airborne IR](../../alternatives/airborne_ir_rim_dixie.md) |
| Model emulator sanity checks | A01, A02, A03, A04 | C03 held-out synthetic tests; historical results stay independent |

Ingest geometry and native dates, assign calibration versus evaluation by whole event, then freeze simulator settings. Initialize only with reference state available at the chosen start; compare subsequent simulated growth at observed interval endpoints. Track observational tolerance for boundaries, timestamps, and coverage. Calibrate parameters only against a disjoint development set with interpretable physics and measurable variables. Report area bias, IoU, boundary displacement, ROS absolute error, and direction circular error, with event-level confidence and observation-window sensitivity. Match day-level records at daily aggregations. A final burned area cannot determine precise ignition or arrival time. Acquire the D01 manifest and one inspectable event first; add D02 only after archive and event-disjointness checks. Dependencies include a documented perimeter rasterizer, interval-matching rules, local environmental data or explicit proxies and stable simulation replay.
