# A05 — Sentinel-2 Level-2A surface reflectance

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | A05 |
| Official name or proposed name | Sentinel-2 Level-2A surface reflectance |
| Developer or publisher | ESA and Copernicus; AWS COG distribution managed by Element 84 |
| Original publication | Not verified |
| Release date | Not verified |
| Current verified version | L2A; pin product and processing baseline |
| Geographical coverage | Global land coverage; archive coverage varies |
| Dataset category | Common |
| Selection priority | High when cloud-free coverage exists |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Pre-event NDVI, NDMI and observation age support susceptibility and time-varying vegetation inputs for spread. They are satellite reflectance indices.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 10 m and 20 m for selected bands |
| Native temporal resolution | Nominal five-day mission coverage; usable observations depend on clouds and dates |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Tile UTM / WGS 84; confirm individual asset |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Not verified |
| Number of channels | Proposed B04, B08, B8A, B11 and scene classification |
| Data types | Scaled reflectance and categorical QA |
| File formats | JP2 or COG GeoTIFF by distributor |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One cloud-screened AOI scene, selected bands and QA |
| Estimated processed size | Not verified |
| Recommended Python libraries | pystac-client, rasterio, numpy, xarray |

## Data structure

B04 red and B08 NIR are 10 m. B8A narrow NIR and B11 SWIR are 20 m. Inspect asset scale and offset across processing baselines and mask clouds, shadow, snow, saturated or defective pixels and nodata using scene classification and provenance. Reflectance is dimensionless after scale/offset.

## Dataset access

Select AOI and dates using the Copernicus Browser or Earth Search STAC linked by the AWS registry. Query Sentinel-2 L2A; record item IDs, asset links and cloud cover, then obtain selected COG windows or JP2 bands and metadata. The browser can require JavaScript and some Copernicus access flows use an account. The AWS listing reports a pause on historical backfill.

**Dataset terms.** Copernicus Sentinel data terms apply. Preserve source credit and check the terms linked by the distributor for notices on derivatives.

[AWS registry](https://registry.opendata.aws/sentinel-2-l2a-cogs/) · [Copernicus Browser](https://browser.dataspace.copernicus.eu/)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Unsupported | Provides no usable elevation layer. |
| Slope | Unsupported | Provides no usable slope layer. |
| Vegetation density | Partial | NDVI and class context proxy vegetation condition or fractional cover. |
| Moisture | Partial | NDMI proxies vegetation water condition; gravimetric fuel moisture requires calibration. |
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

Use a common support for the bands in each index and resample masks with categorical operations. Compute NDVI=(NIR−red)/(NIR+red) and NDMI=(NIR−SWIR)/(NIR+SWIR), guarding small denominators. Keep cloud and time-since-observation channels. Restrict composites to pre-cutoff scenes and never impute using post-fire imagery.

## Training integration

Deliver [64,64,C] index and coverage layers or sample rows for trees. Fit transformations in training only. Test data-age sensitivity and false colour/QA agreement; validate against local fuel samples if translating index values.

## Advantages and limitations

Clouds, smoke, view geometry, seasonality and canopy saturation bias usable imagery. NDMI does not directly quantify live or dead fuel-moisture percentages.

## Final selection decision

**Common environmental input**. Useful pre-fire condition layer where representative imagery exists.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| L2A COGs, STAC, coverage and terms | AWS registry | [Source](https://registry.opendata.aws/sentinel-2-l2a-cogs/) | Description, License and Documentation | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| Preview route | Copernicus Browser | [Source](https://browser.dataspace.copernicus.eu/) | JavaScript application entry | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |

## Acquisition record — 2026-12-20

The [February 7, 2024 Sentinel-2 L2A item](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a/items/S2A_43PFN_20240207_0_L2A) provides four [GeoTIFF crops](sentinel2/samples/) totaling **1,458,714 bytes**. B04 red and B08 NIR are 640 × 640 at 10 m; B11 SWIR and SCL are 320 × 320 at 20 m. All cover the same exact EPSG:32643 pilot bounds. TIFF reads verified full pixel coverage. 99.66% of SCL pixels are in classes 4, 5 or 6 (vegetated, unvegetated or water). A March 11 candidate was rejected after only 20 of 102,400 20 m pixels were valid across the AOI.

The three UInt16 reflectance bands embed the source scale 0.0001 and offset −0.1. Mask DN 0 and invalid SCL before calculating pre-March NDVI/NDMI with observation age. This single scene provides a vegetation-condition and moisture proxy. Contains modified Copernicus Sentinel data (2024). See [source distribution terms](https://registry.opendata.aws/sentinel-2-l2a-cogs/).

See the [acquisition inventory and file manifest](../ACQUIRED_DATA.md#file-manifest) for per-file sizes and SHA-256 values.
