# H10 — NASA SRTM Global 1 arc second V003

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H10 |
| Official name or proposed name | NASA SRTM Global 1 arc second V003 |
| Developer or publisher | NASA and NGA; NASA Earthdata |
| Original publication | Not verified |
| Release date | Not verified |
| Current verified version | SRTMGL1.003 |
| Geographical coverage | Near-global mission footprint |
| Dataset category | Alternatives |
| Selection priority | Terrain fallback |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Supply elevation and derivatives where organizer terrain or A02 has a coverage or quality gap.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 1 arc-second (~30 m) |
| Native temporal resolution | Static DEM |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | February 2000 mission |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | HGT product family; inspect delivery |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One buffered tile |
| Estimated processed size | Not verified |
| Recommended Python libraries | rasterio, pyproj, numpy |

## Data structure

Confirm selected tile format, spacing, vertical datum, coverage and fill values. Preserve v003 void-fill provenance.

## Dataset access

Find SRTMGL1.003 in Earthdata Search using DOI 10.5067/MEASURES/SRTM/SRTMGL1.003 and check Earthdata Login requirement.

**Dataset terms.** Check NASA/USGS citation and selected source distribution terms.

[NASA Open Data](https://data.nasa.gov/dataset/nasa-shuttle-radar-topography-mission-global-1-arc-second-v003-e47e1) · [Earthdata Search](https://search.earthdata.nasa.gov/search)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Supported | Elevation. |
| Slope | Partial | Metric derivation of slope and aspect from DEM. |
| Vegetation density | Unsupported | Provides no vegetation-density information. |
| Moisture | Unsupported | Provides no usable moisture layer. |
| Wind | Unsupported | Provides no wind information. |
| Changing weather | Unsupported | Provides no changing weather fields. |
| Ignition prediction | Partial | Covariate for regional susceptibility; requires separate outcome labels. |
| Fire propagation | Partial | Environmental forcing or static covariate; requires separate fire states. |
| Vulnerable region identification | Partial | Context for hazard or exposure aggregation; requires other layers. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Unsupported | Supplies no independent wildfire outcome labels. |

## Preprocessing strategy

Match vertical datum, reproject and derive gradients with a halo. Compare registration and residuals with A02.

## Training integration

Provide [64,64,C] terrain covariates once the selected layer passes consistency checks.

## Advantages and limitations

Older terrain snapshot, sensor artifacts and limited mission coverage; no weather or fire labels.

## Final selection decision

**Reserve**. Reconsider after primary terrain coverage or accuracy fails or for independent terrain QA.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Product, mission and DOI | NASA Open Data | [Source](https://data.nasa.gov/dataset/nasa-shuttle-radar-topography-mission-global-1-arc-second-v003-e47e1) | Description and Identifier | 2026-12-20 (IST) | Product metadata inspection — Verified from published metadata |
| Tile search route | Earthdata Search | [Source](https://search.earthdata.nasa.gov/search) | Access path in NASA guide | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
