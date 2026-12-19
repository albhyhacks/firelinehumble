# H05 — TS-SatFire

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H05 |
| Official name or proposed name | TS-SatFire |
| Developer or publisher | Zhao, Gerard and Ban; KTH |
| Original publication | [Scientific Data paper](https://doi.org/10.1038/s41597-025-06271-3) |
| Release date | 2025 publication |
| Current verified version | Not verified |
| Geographical coverage | Mostly US |
| Dataset category | Alternatives |
| Selection priority | Reserve satellite monitoring benchmark |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Compare active-fire detection, burned-area mapping and next-day progression using task-specific labels and imagery.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 375 m nominal VIIRS imagery bands; M11 native 750 m |
| Native temporal resolution | Daily monitoring and next-day forecast |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | 3,552 reflectance images |
| Number of scenarios or historical events | 179 fires |
| Historical coverage | January 2017–October 2021 |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | GeoTIFF and ROI CSV; NumPy after processing |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | Not verified |
| Estimated processed size | Not verified |
| Recommended Python libraries | rasterio, pandas, numpy, torch |

## Data structure

Author code builds inputs from GeoTIFF and annual ROI CSV. Inspect spectral band scaling, QA and task-specific masks. Manual QA applies to active fire labels and burned-area test labels as described.

## Dataset access

Get representative data from the paper’s Kaggle route; check account/API requirements. Use author preprocessing and paper figures as preview.

**Dataset terms.** Publication is CC BY 4.0; dataset terms require separate verification.

[Author repository](https://github.com/zhaoyutim/TS-SatFire) · [Scientific Data](https://www.nature.com/articles/s41597-025-06271-3) · [Kaggle](https://www.kaggle.com/datasets/z789456sx/ts-satfire)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Partial | Terrain auxiliary inputs. |
| Slope | Partial | Verify available terrain derivatives. |
| Vegetation density | Partial | Fuel and land cover support vegetation proxies. |
| Moisture | Unsupported | Provides no usable moisture layer. |
| Wind | Partial | Weather and forecast wind must be matched to issue time. |
| Changing weather | Partial | Auxiliary weather supports daily comparisons. |
| Ignition prediction | Partial | Earliest available detections provide event context with uncertain ignition timing. |
| Fire propagation | Partial | Supports the documented source horizon with observation or model uncertainty. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Use at source scale only on events independent of training and tuning. |

## Preprocessing strategy

Preserve observation times and distinguish active fire from burned area. Group events before cropping and inspect overlap with H03.

## Training integration

Train separate temporal segmentation heads for detection, burn mapping and daily forecast. Evaluate event IoU, F1 and valid coverage.

## Advantages and limitations

Satellite scale and daily progression are unsuitable for exact 100 m, 10-minute truth. Auxiliary features have heterogeneous support.

## Final selection decision

**Reserve**. Reconsider for label-quality or multi-task benchmarking.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Code, counts and label QA | Author repository | [Source](https://github.com/zhaoyutim/TS-SatFire) | README and preprocessing | 2026-12-20 (IST) | Author-maintained repository — Verified from repository |
| Methods, format and distribution | Scientific Data | [Source](https://www.nature.com/articles/s41597-025-06271-3) | Usage Notes and Data Availability | 2026-12-20 (IST) | Official publication — Verified from publication |
| Paper-linked archive endpoint | Kaggle | [Source](https://www.kaggle.com/datasets/z789456sx/ts-satfire) | Publication dataset link | 2026-12-20 (IST) | Official publication — Verified from publication |
