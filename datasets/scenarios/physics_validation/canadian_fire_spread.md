# D02 — The Canadian Fire Spread Dataset (CFSDS)

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | D02 |
| Official name or proposed name | The Canadian Fire Spread Dataset (CFSDS) |
| Developer or publisher | Barber et al.; Canadian Forest Service and collaborators |
| Original publication | [The Canadian Fire Spread Dataset](https://doi.org/10.1038/s41597-024-03436-4) |
| Release date | 2024-07-11 |
| Current verified version | v1.0 described in publication; current OSF revision Not verified |
| Geographical coverage | Forested Canada |
| Dataset category | Physics and historical validation |
| Selection priority | Conditional historical validation |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Compare daily growth and burned area on regional transfer cases. Use 2018 for development and reserve 2021 events for held-out evaluation if access, rights and event independence can be established.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 180 m |
| Native temporal resolution | Daily reconstructed day of burning |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Forested Canadian fires over 1,000 ha; count Not verified here |
| Historical coverage | 2002–2021 published release |
| Number of channels | 50 covariates described; arrival raster is separate |
| Data types | Not verified |
| File formats | GeoTIFF and CSV per publication |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One fire-arrival raster if listing permits; proposed 2018 and 2021 archive subsets |
| Estimated processed size | Not verified |
| Recommended Python libraries | rasterio, geopandas, pandas, numpy |

## Data structure

Publication lists YEAR_NFIREID_krig.tif with day-of-year arrival and the pixel table Firegrowth_pts_v1_YEAR.csv plus a daily summary table. Based on perimeter and MODIS/VIIRS detections with interpolated day of arrival. Confirm CRS, day codes, NoData, date/year rollover, fire IDs and valid support.

## Dataset access

Use the [OSF dataset DOI](https://doi.org/10.17605/OSF.IO/F48RY) and Data Records section of the paper. The supplied OSF page and file listing API were inaccessible in the research interface; publication text was verified using indexed publisher and PMC copies. Reported 2018 (about 1.84 MB) and 2021 (about 3.82 MB) archive sizes are prior figures with current listing and sizes unverified. Check the OSF files listing, then ask authors or institutional archive for a permitted alternative if unavailable.

**Dataset terms.** Dataset terms Not verified from OSF. Publication access does not establish archive permissions.

[PubMed Central publication](https://pmc.ncbi.nlm.nih.gov/articles/PMC11239873/) · [OSF dataset](https://osf.io/f48ry/)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Partial | Topographic covariates described in data paper. |
| Slope | Partial | Published environmental summaries include terrain features. |
| Vegetation density | Partial | Derived forest attributes provide density context at source scale. |
| Moisture | Partial | Weather and fire-danger moisture-related indices are proxies. |
| Wind | Partial | Daily wind summaries serve historical covariates. |
| Changing weather | Partial | Daily meteorological variables and indices describe conditions. |
| Ignition prediction | Partial | Earliest available detections provide event context with uncertain ignition timing. |
| Fire propagation | Partial | Supports the documented source horizon with observation or model uncertainty. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Use at source scale only on events independent of training and tuning. |

## Preprocessing strategy

Keep original spatial support and reconstruct daily cumulative masks from arrival codes. Aggregate simulation outputs to days and compare over matching extents, respecting missing days and perimeter/coverage masks. Screen H02 for event and source overlap, especially 2017–2021.

## Training integration

Prefer external day-scale spread evaluation with area bias, daily IoU, cumulative agreement and uncertainty by fire. Avoid splitting same-event rasters or extracting post-arrival covariates for forecast inputs.

## Advantages and limitations

Large-fire selection, boreal transfer, kriging, data access and ownership terms limit adoption. Interpolated day-of-burning is an estimate; precision is insufficient for exact arrival or intervals under a day.

## Final selection decision

**Conditional alternative**. Compact yearly subsets could support coarse external checks once the file listing, terms and overlap checks pass.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Fire threshold, support, products and data DOI | PubMed Central publication | [Source](https://pmc.ncbi.nlm.nih.gov/articles/PMC11239873/) | Methods and Data Records | 2026-12-20 (IST) | Official publication — Verified from publication |
| Archive link and sizes remain unverified | OSF dataset | [Source](https://osf.io/f48ry/) | Access attempt; file listing unavailable | — | Unverified external claim or inaccessible endpoint — Unverified; verification attempt 2026-12-20 (IST) |
