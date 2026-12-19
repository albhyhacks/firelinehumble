# Dataset comparison and role-specific order

Rankings are qualitative engineering priorities within a task. They reflect the required horizon and grid, regional relevance, outcome quality, independent event coverage and feasible sample access. The ordering can change after organizer intake or sample verification. See the [registry](DATASET_REGISTRY.md) for source links and all dataset roles.

## Ignition prediction

| Order | Dataset | Spatial, temporal and environmental coverage | Labels and regional relevance | Size, access, licence and prep | Training and validation |
| --- | --- | --- | --- | --- | --- |
| 1 | [B01 Tamil Nadu–Karnataka](scenarios/ignition_prediction/tamil_nadu_karnataka.md) | ~500 m harmonized, mixed vintages, land-cover/terrain/human covariates plus VPD | Indian regional relevance; MODIS detection-based 2023 labels and sampled background | Repository TIFF listing; bytes and data rights pending, moderate alignment and leakage audit | First susceptibility benchmark; blocked validation and no calibrated ten-minute probabilities |
| 2 | [B02 FIRMS integration](scenarios/ignition_prediction/regional_ignition_dataset.md) | Proposed footprints and event windows with organizer, weather, vegetation and access data | Better regional control and quality-aware coverage, detection-to-ignition gap remains | Proposed; high integration effort, granule access and combined licence checks | Primary regional dataset after build; independent temporal and spatial validation planned |
| Reserve | [H11 FSI](alternatives/forest_survey_india.md) | Sensor-dependent points and dates | Indian archival alerts with possible FIRMS overlap | Verify export schema, terms and pilot | Regional evidence after deduplication |

## Short-term fire propagation

| Order | Dataset | Spatial and temporal compatibility | Features and label realism | Storage, access and licence | Integration and validation |
| --- | --- | --- | --- | --- | --- |
| 1 target | [C03 FIRELINE generated](scenarios/fire_propagation/fireline_synthetic_dataset.md) | Exact 64 × 64, 100 m, 10-minute design | Organizer-aligned covariates; synthetic target | 317.97–1,589.84 MiB estimated under documented assumptions; generate after intake | Primary target-domain train/fine-tune, held-out simulation evaluation |
| 2 transfer | [C01 Google ConvLSTM](scenarios/fire_propagation/google_wildfire_convlstm.md) | 30 m, 126 × 126 (3.78 km), 15 minutes | FARSITE states, weather/fuel held constant within case, California terrain and controlled cases | Public TFRecord per authors; verify byte count and data rights | Patch-based transfer plus target head, no independent historical truth |
| 3 transfer | [C02 Sim2Real-Fire mini](scenarios/fire_propagation/sim2real_fire.md) | Nominal 30 m, hourly; mini files/support pending | Five feature families, synthetic training and annotated historical testing | OneDrive mini listed; package bytes/schema pending; supplement declares Apache-2.0 | Separate hourly objective, multimodal transfer and lineage-aware external tests |
| Reserve | [H08 MMFire](alternatives/mmfire.md), [H07 FireBench](alternatives/firebench.md) | MMFire shape matches, physical spacing unverified; FireBench fine-scale seconds and limited extent | Synthetic ambiguity or resolved simulation fields | MMFire 439.3 MB ZIP; FireBench case-size/rights checks | Uncertainty or physics studies, limited direct transfer |
| Longer horizon | [H01 PyroStack](alternatives/pyrostack.md), [H02 DailyWildfireCAN](alternatives/dailywildfirecan.md), [H03 WildfireSpreadTS](alternatives/wildfire_spread_ts.md), [H04 ABNextFire](alternatives/abnextfire.md), [H05 TS-SatFire](alternatives/ts_satfire.md), [H09 Google Next Day](alternatives/google_next_day.md) | 12-hour or daily targets, varying spatial support | Multimodal external data, mostly North American; satellite-derived labels or arrival reconstruction | See profiles; documented costs include PyroStack 31.7 GB, H03 48.4 GB and H02 over 600 GB complete | Secondary benchmark per native horizon; high overlap and domain audit priority |

## Historical validation

| Order | Dataset | Space/time and features | Labels and geographic transfer | Storage, licence and acquisition | Appropriate validation |
| --- | --- | --- | --- | --- | --- |
| 1 | [D01 PT-FireSprd v2](scenarios/physics_validation/pt_firesprd.md) | Progression geometries; irregular windows and behaviour descriptors | Multi-source reconstructions in Portugal; 155 large fires | 251.8 MB ZIP listing; v2 schemas and rights require intake | ROS, directional error, growth and perimeter comparisons |
| 2 conditional | [D02 Canadian Fire Spread](scenarios/physics_validation/canadian_fire_spread.md) | 180 m; daily covariates and arrival rasters | Interpolated day-of-burning for large Canadian fires | OSF listing unverified; 2018/2021 candidate archives/rights pending | Daily area/IoU with independent events; audit H02 overlap |
| Reserve | [H12 airborne IR](alternatives/airborne_ir_rim_dixie.md), [H06 GOFER](alternatives/gofer.md), [H01 PyroStack](alternatives/pyrostack.md) | Irregular airborne snapshots, hourly GOES reconstruction and 12-hour progressions respectively | Historical US events with heterogeneous sensor and model lineage | H12 27.8 MB compressed, H06 inspect event assets, H01 31.7 GB; check record terms | Optional held-out time-window and area comparisons |

## Common environmental inputs

| Order within purpose | Common input | Rationale | Acquisition and validation constraint |
| --- | --- | --- | --- |
| 1 across all required fields | [A01 Organizer](common/organizer_datasets.md) | Project source of record | Await specifications, file inventory and permissions |
| Next for terrain | [A02 DEM](common/copernicus_dem.md), [H10 SRTM](alternatives/nasa_srtm.md) reserve | Elevation and derived slope/aspect | Verify metric alignment, surface and vertical-datum limitations |
| Next for cover and condition | [A03 WorldCover](common/esa_worldcover.md), [A05 Sentinel-2](common/sentinel2.md) | Class proportions and spectral proxies complement measured organizer fields | Check class mapping and pre-fire QA; no direct fuel mass or moisture measurement |
| Next for weather | [A04 ERA5](common/era5.md); [H13 NOAA stations](alternatives/noaa_ghcnh.md) reserve | Hourly forcing plus possible station corroboration | Coarse reanalysis versus sparse stations; cache measured support and terms |
| Next for movement/exposure | [A06 OSM](common/openstreetmap.md) | Local vector context and route geometry | Assess coverage, snapshot time and ODbL obligations |
| Next for event detection and coverage | [A07 FIRMS](common/nasa_firms.md), [A08 VIIRS masks](common/viirs_fire_masks.md) | Point detections plus quality-aware coverage eligibility | Coarse support, partial view and distinct credentials/routes |

The [final selection](FINAL_SELECTION.md) records intake gates. None of these rankings implies experimentally proven FIRELINE performance.
