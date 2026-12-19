# H13 — Global Historical Climatology Network hourly

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H13 |
| Official name or proposed name | Global Historical Climatology Network hourly |
| Developer or publisher | NOAA NCEI and contributing meteorological networks |
| Original publication | Not verified |
| Release date | Not verified |
| Current verified version | Version 1 metadata |
| Geographical coverage | Global land stations |
| Dataset category | Alternatives |
| Selection priority | Weather corroboration |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Check ERA5 wind, temperature, humidity and precipitation where nearby station observations are representative.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Station points |
| Native temporal resolution | Hourly and synoptic |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Not verified |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | PSV and Parquet |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | A nearby station and selected period |
| Estimated processed size | Not verified |
| Recommended Python libraries | pandas, pyarrow, geopandas |

## Data structure

NCEI harmonizes station series, flags and station metadata. Inspect units, UTC convention, observation type, elevation, moves and missingness codes.

## Dataset access

Use NCEI dataset search or bulk access for station/year. Review provider service status if data access is interrupted.

**Dataset terms.** Confirm selected NCEI and contributing data terms before redistribution.

[NCEI](https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly) · [NCEI metadata](https://www.ncei.noaa.gov/access/metadata/landing-page/bin/iso?id=gov.noaa.ncdc%3AC01688)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Spatial joins produce target-grid context while preserving point or footprint support. |
| 100 m spacing | Unsupported | Point or footprint support does not establish 100 m observational coverage. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Unsupported | Provides no usable elevation layer. |
| Slope | Unsupported | Provides no usable slope layer. |
| Vegetation density | Unsupported | Provides no vegetation-density information. |
| Moisture | Partial | Humidity, dew point and precipitation depend on station coverage. |
| Wind | Partial | Wind depends on station fields, height and quality. |
| Changing weather | Supported | Timestamped station weather with QA. |
| Ignition prediction | Partial | Covariate for regional susceptibility; requires separate outcome labels. |
| Fire propagation | Partial | Environmental forcing or static covariate; requires separate fire states. |
| Vulnerable region identification | Partial | Context for hazard or exposure aggregation; requires other layers. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | External weather check with checked lineage; no wildfire outcomes. |

## Preprocessing strategy

Match simultaneous station and reanalysis data, handle exposure differences, reject invalid flags and keep gaps. Check possible assimilation overlap before claiming independence.

## Training integration

Compare wind direction/speed and weather residuals; fit corrections with separate station/time holdouts if used. No spread target.

## Advantages and limitations

Sparse and uneven station coverage and point representativeness preclude direct 100 m weather mapping. NCEI notes possible access delays.

## Final selection decision

**Reserve**. Reconsider when station coverage supports an independent local weather or bias check.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Coverage, formats, access and QC | NCEI | [Source](https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly) | Overview, Bulk Download and QC | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| Version metadata | NCEI metadata | [Source](https://www.ncei.noaa.gov/access/metadata/landing-page/bin/iso?id=gov.noaa.ncdc%3AC01688) | Collection record | 2026-12-20 (IST) | Product metadata inspection — Verified from published metadata |
