# H06 — GOES-Observed Fire Event Representation

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H06 |
| Official name or proposed name | GOES-Observed Fire Event Representation |
| Developer or publisher | Liu et al.; UCI and collaborators |
| Original publication | [ESSD paper](https://doi.org/10.5194/essd-16-1395-2024) |
| Release date | 2024 publication |
| Current verified version | 0.2 |
| Geographical coverage | California benchmark |
| Dataset category | Alternatives |
| Selection priority | Reserve hourly reconstructions |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Provides GOES-derived perimeter, active lines and spread rate for large California fires.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | GOES source ~2 km at equator; output geometries derived |
| Native temporal resolution | Hourly reconstruction |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | 28 large events |
| Historical coverage | 2019–2021 |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | Not verified |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One event if separately exposed |
| Estimated processed size | Not verified |
| Recommended Python libraries | geopandas, pandas, shapely |

## Data structure

GOFER-Combined, East and West variants are distinct. Inspect Zenodo package for actual output formats and schema; the repository provides code and interactive preview.

## Dataset access

Follow author repository to data DOI 10.5281/zenodo.8327265 and Earth Engine preview. Browse without downloading the full set, then check product-specific terms.

**Dataset terms.** Verify the chosen version’s published licence and attribution.

[Author repository](https://github.com/tianjialiu/GOFER) · [Zenodo DOI](https://doi.org/10.5281/zenodo.8327265)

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
| Moisture | Unsupported | Provides no usable moisture layer. |
| Wind | Unsupported | Provides no wind information. |
| Changing weather | Unsupported | Provides no changing weather fields. |
| Ignition prediction | Partial | Earliest available detections provide event context with uncertain ignition timing. |
| Fire propagation | Partial | Supports the documented source horizon with observation or model uncertainty. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Use at source scale only on events independent of training and tuning. |

## Preprocessing strategy

Retain hourly boundaries and coverage; compare matching intervals and group all variants by fire ID.

## Training integration

Use external geometry IoU, growth error and ROS comparisons at source support. Avoid direct training on the same events used for physics validation.

## Advantages and limitations

Coarse GOES observations, algorithmic smoothing and large-fire regional selection limit transfer. Sensor imaging frequency differs from hourly product output.

## Final selection decision

**Reserve**. Reconsider for independent hourly-scale perimeter benchmarking with documented lineage.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Events, variants, cadence and preview | Author repository | [Source](https://github.com/tianjialiu/GOFER) | Overview and Publications | 2026-12-20 (IST) | Author-maintained repository — Verified from repository |
| Data DOI linked by authors | Zenodo DOI | [Source](https://doi.org/10.5281/zenodo.8327265) | Published data availability | 2026-12-20 (IST) | Official publication — Verified from publication |
