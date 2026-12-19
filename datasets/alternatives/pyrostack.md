# H01 — PyroStack

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H01 |
| Official name or proposed name | PyroStack |
| Developer or publisher | PyroStack creators; author repository and Zenodo |
| Original publication | Not verified |
| Release date | 2026-06-10 |
| Current verified version | 1.0 |
| Geographical coverage | Contiguous US and Alaska |
| Dataset category | Alternatives |
| Selection priority | Conditional external benchmark |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Standardized US event histories support environmental initialization, 12-hour spread prediction and comparison.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Nested 30 m to 9 km |
| Native temporal resolution | Hourly weather; 12-hour progression |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | 6,994 per Zenodo |
| Historical coverage | Not verified |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | ZIP-delivered yearly bundles; inspect member formats |
| Compression formats | ZIP |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | 31.7 GB compressed |
| Smallest practical downloadable subset | Dataset_README.md (4.7 kB); select a year or event if available |
| Estimated processed size | Not verified |
| Recommended Python libraries | rasterio, xarray, geopandas |

## Data structure

Zenodo lists Dataset_README.md and annual fires_YYYY.zip bundles. Inspect terrain, vegetation, fuel, meteorology and fire schemas, grid extents, timing and mask semantics from the README.

## Dataset access

Inspect the Zenodo README and file preview, pin 10.5281/zenodo.20434804 and check per-file hashes. See author repository for code.

**Dataset terms.** CC BY 4.0 in Zenodo. Attribute creators and DOI, link the licence and note changes. Check upstream layer notices before redistribution.

[Zenodo](https://zenodo.org/records/20434804) · [Repository](https://github.com/aryarksub/PyroStack)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Partial | Topography is listed. |
| Slope | Partial | Derive slope where DEM is available. |
| Vegetation density | Partial | Fuel and vegetation indicators have mixed support. |
| Moisture | Partial | Meteorology supports proxies; inspect moisture channels. |
| Wind | Partial | Verify wind variables, units and heights. |
| Changing weather | Supported | Provides hourly meteorology. |
| Ignition prediction | Partial | Earliest available detections provide event context with uncertain ignition timing. |
| Fire propagation | Partial | Supports the documented source horizon with observation or model uncertainty. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Use at source scale only on events independent of training and tuning. |

## Preprocessing strategy

Preserve weather support and native 12-hour targets; hold out full incidents across all overlapping US collections.

## Training integration

Use a 12-hour segmentation baseline [B,T,H,W,C] with masked BCE and event IoU. Harmonize fuels and validate geographic transfer separately.

## Advantages and limitations

Transfer size, foreign region, mixed support and 12-hour labels limit target use. No intervention labels.

## Final selection decision

**Conditional alternative**. Reconsider when a cost-effective subset and longer-horizon US benchmark are needed.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Counts, support and bytes | Zenodo | [Source](https://zenodo.org/records/20434804) | Description and Files | 2026-12-20 (IST) | Dataset manifest or archive listing — Verified from provider listing |
| Author code | Repository | [Source](https://github.com/aryarksub/PyroStack) | README | 2026-12-20 (IST) | Author-maintained repository — Verified from repository |
