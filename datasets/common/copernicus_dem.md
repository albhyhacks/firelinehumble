# A02 — Copernicus DEM GLO-30 Public

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | A02 |
| Official name or proposed name | Copernicus DEM GLO-30 Public |
| Developer or publisher | Copernicus Programme; AWS distribution managed by Sinergise |
| Original publication | Not verified |
| Release date | 2021 release on AWS |
| Current verified version | AWS 2021 release; inspect tile revision |
| Geographical coverage | Near global public land coverage with exclusions |
| Dataset category | Common |
| Selection priority | High; terrain fallback to organizer |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Provides terrain elevation inputs for physics, a slope or aspect feature source for predictive models and terrain cost context for movement and exposure.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | About 30 m (1 arc-second nominal) |
| Native temporal resolution | Static surface model |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Geographic WGS 84 for source product; verify vertical datum and tile metadata |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Not verified |
| Number of channels | One elevation band for AWS DEM tile; auxiliary layers depend on distribution |
| Data types | Not verified |
| File formats | GeoTIFF / COG |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One intersecting source tile or window plus derivative halo |
| Estimated processed size | Not verified |
| Recommended Python libraries | rasterio, pyproj, numpy |

## Data structure

AWS distributes elevation tiles as COGs. Read height, affine, nodata, scale and bounds from tile and confirm vertical reference from versioned product handbook. Surface elevation includes canopy and buildings. Ocean absence and land voids need distinct treatment.

## Dataset access

Use the AWS registry public bucket or select the DEM collection through Copernicus Data Space. List tiles that intersect the buffered AOI and read a COG window or obtain those objects. Use the Data Space browser for AOI review and check account requirements for its chosen interface.

**Dataset terms.** Copernicus DEM GLO-30 licence terms. Follow the licence linked by the AWS registry for credit, notices and downstream distribution; preserve its text with the manifest.

[AWS catalog](https://registry.opendata.aws/copernicus-dem/) · [Copernicus Data Space](https://dataspace.copernicus.eu/)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Supported | Supplies surface elevation in metres. |
| Slope | Partial | Derive slope and aspect in a metric CRS with a documented stencil. |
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

Project to the common metric CRS, handle voids with coverage masks, derive gradients using a halo and record derivative scale. Compare native-scale derivatives aggregated to 100 m with slopes derived from the target DEM. Avoid averaging wrapped aspect angles; retain sin/cos or vector gradients.

## Training integration

Feed elevation and gradients as [64,64,C] covariates to the spread model or geometry-matched rows to a tree classifier. Verify elevation residuals, accepted slope ranges and orientation before downstream use.

## Advantages and limitations

Public gaps, surface artifacts, variable ground footprint with latitude and coastal handling affect local terrain. Independent terrain QA is possible, while validation requires a separate fire outcome source.

## Final selection decision

**Common environmental input**. An open documented 30 m terrain source with a local window workflow; organizer terrain remains authoritative.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| GLO-30 spacing, DSM, coverage, release and data terms | AWS catalog | [Source](https://registry.opendata.aws/copernicus-dem/) | Description, License and Resources | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| Provider portal and browse options | Copernicus Data Space | [Source](https://dataspace.copernicus.eu/) | Explore Data and Documentation | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |

## Acquisition record — 2026-12-20

[ooty-glo30.tif](copernicus_dem/samples/ooty-glo30.tif), **425,319 bytes**, is a crop of the [N11E076 COG](https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N11_00_E076_00_DEM/Copernicus_DSM_COG_10_N11_00_E076_00_DEM.tif). Verified 361 × 361 native pixels in EPSG:4326 at 1 arc-second, one Float32 elevation band, and 130,321 finite cells. The static DSM reports EGM2008 orthometric heights. The buffered crop supports offline elevation and metric slope derivation; it was not resampled. The [Copernicus licence](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf) permits distribution with the Article 6 notices below.

> produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved

> The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30

See the [acquisition inventory and file manifest](../ACQUIRED_DATA.md#file-manifest) for per-file sizes and SHA-256 values.
