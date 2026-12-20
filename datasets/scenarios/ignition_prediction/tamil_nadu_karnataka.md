# B01 — Tamil Nadu–Karnataka wildfire WUI-PI supplementary dataset

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | B01 |
| Official name or proposed name | Tamil Nadu–Karnataka wildfire WUI-PI supplementary dataset |
| Developer or publisher | Saxena, U and R; author repository |
| Original publication | [Spatial bias in wildfire ignition models using a wildland urban Interface Pressure Index in the Tamil Nadu and Karnataka Belt](https://doi.org/10.3389/ffgc.2026.1857505) |
| Release date | 2026 publication |
| Current verified version | Published supplement; tagged data release Not verified |
| Geographical coverage | Tamil Nadu–Karnataka belt, India |
| Dataset category | Ignition prediction |
| Selection priority | Primary regional susceptibility candidate |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

A regional benchmark for Random Forest and XGBoost susceptibility. It supplies a practical reference for covariates and spatial bias checks in southern India.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Approximately 500 m harmonized raster grid |
| Native temporal resolution | Mixed-year feature layers and 2023 fire occurrences |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | About 1.33 million complete-case pixels reported before sampled model sets |
| Number of scenarios or historical events | Not verified |
| Historical coverage | 2023 MOD14A1 labels; mixed vintages for covariates |
| Number of channels | Ten TIFF layers in repository listing; paper constructs WUI-PI |
| Data types | Not verified |
| File formats | GeoTIFF; associated notebook and extraction scripts |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One label and one predictor TIFF for metadata check; all required bands for benchmark |
| Estimated processed size | Not verified |
| Recommended Python libraries | rasterio, numpy, scikit-learn, xgboost |

## Data structure

The repository lists LST_TN_KA.tif, NDVI_TN_KA.tif, VPD_TN_KA_FIXED.tif, aspect_TN_KA.tif, builtup_density_TN_KA.tif, fire_labels2.tif, forest.tif, fragmentation.tif, ntl2.tif and road_density.tif at the root. The paper describes a binary MOD14A1 FireMask >6 2023 label and VPD as a sensitivity variable. Confirm GeoTIFF CRS, NoData, encoding, units and band properties from the headers.

## Dataset access

Pin the revision in the author repository, open the Data Layers table, fetch the smallest representative TIFFs individually, and use repository figures for preview. Check for Git LFS pointer files and verify actual payloads before integrating. Public repository browsing needs no login; individual data availability remains untested.

**Dataset terms.** Dataset redistribution terms Not verified. Check the explicit data permissions and upstream layer terms before reuse or redistribution.

[Author repository](https://github.com/RelativelyBurberry/wildfire-wuipi) · [Frontiers paper](https://www.frontiersin.org/journals/forests-and-global-change/articles/10.3389/ffgc.2026.1857505/full)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Unsupported | Provides no usable elevation layer. |
| Slope | Unsupported | Provides no usable slope layer. |
| Vegetation density | Partial | NDVI, forest cover and fragmentation covariates represent vegetation indirectly. |
| Moisture | Partial | NDVI or VPD indicate condition and atmospheric demand, with no measured fuel moisture. |
| Wind | Unsupported | Provides no wind information. |
| Changing weather | Unsupported | Provides no changing weather fields. |
| Ignition prediction | Partial | Label is observed 2023 thermal occurrence at coarse grid support. |
| Fire propagation | Partial | Environmental forcing or static covariate; requires separate fire states. |
| Vulnerable region identification | Partial | Context for hazard or exposure aggregation; requires other layers. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Use held-out spatial blocks or independent years; same-year background samples limit calibration. |

## Preprocessing strategy

Verify native/effective support and pixel alignment before complete-case masking. Record mixed acquisition vintages and reproduce the paper’s background definition for comparison. Rebuild robust background samples in B02 with coverage, buffers and weights. Use spatial blocks and leave years out where independent labels are acquired.

## Training integration

Train [N,F] tabular models against occurrence/background classes; emit a susceptibility score plus mask. Fit scaling and thresholds on training/validation blocks; report PR-AUC, top-risk lift and spatial holdout variance. Reserve probability calibration for a defined outcome and representative event exposure.

## Advantages and limitations

Paper randomly sampled about ten nondetection pixels per fire sample. Nondetection mixes unobserved and true no-fire conditions and imposed prevalence alters posterior scores. A common 500 m grid does not improve the MODIS detection footprint. Mixed-year covariates and spatial autocorrelation can inflate random-split results.

## Final selection decision

**Primary training candidate**. Regional relevance and inspectable rasters justify its primary benchmark role. Transfer to the target domain depends on event-aware and spatially blocked checks.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Rasters, notebook, extraction script | Author repository | [Source](https://github.com/RelativelyBurberry/wildfire-wuipi) | Repository Structure and Data Layers | 2026-12-20 (IST) | Author-maintained repository — Verified from repository |
| Approximate 500 m grid, vintages, label threshold and sampling | Frontiers paper | [Source](https://www.frontiersin.org/journals/forests-and-global-change/articles/10.3389/ffgc.2026.1857505/full) | Table 1, sampling methods and results | 2026-12-20 (IST) | Official publication — Verified from publication |

## Acquisition record — 2026-12-20

All ten author GeoTIFFs (**67,886,232 bytes**) are present under **tamil_nadu_karnataka/local/** from [pinned author revision 12b8f42](https://github.com/RelativelyBurberry/wildfire-wuipi/tree/12b8f422bf89953e354992e7b8e29b11bfcf8366). Each was read as a 2,312 × 1,404 single-band raster in EPSG:4326 with approximately 0.00449° spacing. The 2023 binary occurrence file has 16,063 value-1 pixels. The forest and fragmentation rasters have different origins from the label despite equal dimensions. Six covariates contain NaNs without an explicit NoData tag. Align by geotransform and apply a finite-value mask before assembling the regional susceptibility benchmark. The zero-valued label pixels do not provide confirmed non-ignition records.

The upstream MIT file addresses software. Dataset redistribution permission and upstream layer terms remain unverified. Keep the ten original files local for research and use the pinned sources for authorized teammates.

See the [acquisition inventory and file manifest](../../ACQUIRED_DATA.md#file-manifest) for per-file sizes and SHA-256 values.
