# A03 — ESA WorldCover 2021

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | A03 |
| Official name or proposed name | ESA WorldCover 2021 |
| Developer or publisher | ESA WorldCover consortium |
| Original publication | Not verified |
| Release date | 2022 release |
| Current verified version | 2021 v200 |
| Geographical coverage | Global |
| Dataset category | Common |
| Selection priority | High; land cover and fuel proxy |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Supplies land-cover categories for fuel lookup assumptions, a vegetation fraction proxy, built-up exposure and water context. It contributes common covariates for ignition and propagation.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 10 m |
| Native temporal resolution | Annual land-cover snapshot for 2021 |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Global land product; 3° × 3° tiles |
| Coordinate reference system | EPSG:4326 distribution; confirm per asset |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | 2021 reference year |
| Number of channels | One categorical map band; annual composites are separate |
| Data types | Categorical integer class codes |
| File formats | GeoTIFF / COG |
| Compression formats | COG tiles; nested ZIP packaging for Zenodo macrotiles |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | About 117 GB for the global Map layer per Product User Manual |
| Smallest practical downloadable subset | Indexed AOI tile or COG window |
| Estimated processed size | Not verified |
| Recommended Python libraries | rasterio, numpy, geopandas |

## Data structure

Read the class legend and store class codes, validity masks and per-cell fractions. Tree cover, shrubland, grassland, water and built-up classes are categorical. Actual fuel mass and density require a locally justified conversion or external calibration.

## Dataset access

Use the data-access page tile index and COG links or inspect the WorldCover viewer linked there. Download the map asset for one tile covering the AOI, separately from annual imagery composites. Check exact tile, product year and archive range.

**Dataset terms.** CC BY 4.0 for WorldCover map as published by the provider. Credit ESA WorldCover and use the provider citation and version statement.

[ESA WorldCover](https://esa-worldcover.org/en/data-access) · [Product User Manual](https://worldcover2021.esa.int/data/docs/WorldCover_PUM_V2.0.pdf)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Unsupported | Provides no usable elevation layer. |
| Slope | Unsupported | Provides no usable slope layer. |
| Vegetation density | Partial | Vegetation class fractions and cover proxies; fuel mass needs calibration. |
| Moisture | Unsupported | Provides no usable moisture layer. |
| Wind | Unsupported | Provides no wind information. |
| Changing weather | Unsupported | Provides no changing weather fields. |
| Ignition prediction | Partial | Covariate for regional susceptibility; requires separate outcome labels. |
| Fire propagation | Partial | Environmental forcing or static covariate; requires separate fire states. |
| Vulnerable region identification | Partial | Built-up and water classes supply exposure and context proxies. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Unsupported | Supplies no independent wildfire outcome labels. |

## Preprocessing strategy

Aggregate valid source pixels to proportions and retain coverage. Use mode or nearest neighbour only when a discrete map is needed. Version the mapping from cover classes to locally calibrated fuel families and propagate unknown classes.

## Training integration

Use one fraction per relevant class plus coverage as [64,64,C] or sample as tabular covariates. Check class agreement and compare decisions with organizer fuel or vegetation maps.

## Advantages and limitations

One reference year; land change, mixed classes and regional misclassification can shift the proxy. The 2020 and 2021 algorithms differ, so cross-year class differences alone are unsuitable for estimating land-cover change.

## Final selection decision

**Common environmental input**. Provides fine-scale categorical context that complements organizer density and exposure information.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Map version, access, DOI and viewer | ESA WorldCover | [Source](https://esa-worldcover.org/en/data-access) | WorldCover products, Download and License | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| Map sizing, product support, CRS and terms | Product User Manual | [Source](https://worldcover2021.esa.int/data/docs/WorldCover_PUM_V2.0.pdf) | Section 5 | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |

## Acquisition record — 2026-12-20

[ooty-worldcover-2021.tif](esa_worldcover/samples/ooty-worldcover-2021.tif), **137,997 bytes**, is the native-pixel crop of the [WorldCover 2021 v200 N09E075 COG](https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/ESA_WorldCover_10m_2021_v200_N09E075_Map.tif). Verified 1,200 × 1,200 UInt8 GeoTIFF in EPSG:4326, nominal 10 m, with 1,440,000 valid cells. Present codes are 10, 30, 40, 50, 60 and 80 (tree cover, grassland, cropland, built-up, bare/sparse vegetation and permanent water). Aggregate class fractions at 100 m for vegetation and exposure proxies. This is a static 2021 land-cover map.

Licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Cropped layer © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium. Cite [Zanaga et al.](https://doi.org/10.5281/zenodo.7254221).

See the [acquisition inventory and file manifest](../ACQUIRED_DATA.md#file-manifest) for per-file sizes and SHA-256 values.
