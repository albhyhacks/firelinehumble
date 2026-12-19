# H09 — Next Day Wildfire Spread

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H09 |
| Official name or proposed name | Next Day Wildfire Spread |
| Developer or publisher | Huot et al.; Google Research and collaborators |
| Original publication | [Dataset publication preprint](https://arxiv.org/abs/2112.02447) |
| Release date | 2021 preprint; 2022 publication |
| Current verified version | Not verified |
| Geographical coverage | United States |
| Dataset category | Alternatives |
| Selection priority | Reserve daily baseline |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Historical daily segmentation benchmark with satellite-derived current and next-day fire masks.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 1 km |
| Native temporal resolution | Daily |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Not verified |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | TFRecord |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One shard if selectable in archive |
| Estimated processed size | Not verified |
| Recommended Python libraries | tensorflow, numpy |

## Data structure

Data combine 2D fire masks, topography, vegetation, weather, drought and population. Inspect TFRecord schema for mask values and source units.

## Dataset access

Use original paper-linked Kaggle dataset, with account/API if required. Preview paper examples before fetching a shard.

**Dataset terms.** Verify Kaggle dataset and underlying product terms before redistribution.

[Author paper](https://arxiv.org/abs/2112.02447) · [Kaggle](https://www.kaggle.com/fantineh/next-day-wildfire-spread)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Partial | Topography covariate. |
| Slope | Unsupported | Provides no usable slope layer. |
| Vegetation density | Partial | Vegetation feature is a proxy. |
| Moisture | Partial | Drought and weather features are coarse proxies. |
| Wind | Partial | Weather includes wind context; check conventions. |
| Changing weather | Partial | Daily environmental context. |
| Ignition prediction | Partial | Earliest available detections provide event context with uncertain ignition timing. |
| Fire propagation | Partial | Supports the documented source horizon with observation or model uncertainty. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Use at source scale only on events independent of training and tuning. |

## Preprocessing strategy

Keep unknown masks and pair chronology. Audit overlap with other US fire collections and keep one event per split.

## Training integration

Fit daily U-Net against persistence and evaluate held-out event PR-AUC and IoU.

## Advantages and limitations

1 km and 24-hour support limit immediate relevance; sensor detections and source inputs have uncertainty.

## Final selection decision

**Reserve**. Reconsider if a separate public daily baseline is needed.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Spatial support, feature families and download reference | Author paper | [Source](https://arxiv.org/abs/2112.02447) | Data set | 2026-12-20 (IST) | Official publication — Verified from publication |
| Paper-linked data route | Kaggle | [Source](https://www.kaggle.com/fantineh/next-day-wildfire-spread) | Publication download footnote | 2026-12-20 (IST) | Official publication — Verified from publication |
