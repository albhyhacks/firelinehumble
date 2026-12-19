# H04 — ABNextFire

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H04 |
| Official name or proposed name | ABNextFire |
| Developer or publisher | Marjani, Mahdianpari and Mohammadimanesh |
| Original publication | [IEEE paper](https://doi.org/10.1109/JSTARS.2026.3677699) |
| Release date | 2026 paper |
| Current verified version | Not verified |
| Geographical coverage | Alberta, Canada |
| Dataset category | Alternatives |
| Selection priority | Reserve provincial spread benchmark |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Alberta wildfire prediction dataset using Landsat imagery and environmental variables.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Not verified |
| Native temporal resolution | Next-day task; verify label observation times |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | 2001–2019 |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | Not verified |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | Not verified |
| Estimated processed size | Not verified |
| Recommended Python libraries | rasterio, numpy, torch |

## Data structure

Repository describes precipitation, surface pressure and leaf area among inputs. Inspect the label timing, distribution formats, array size, missing values and CRS against the publisher data links.

## Dataset access

Use the repository README links and paper preview. Check manifest, sample availability and authentication through publisher delivery.

**Dataset terms.** Dataset terms Not verified; check data access and upstream notices.

[Author repository](https://github.com/BEEILAB/Wildfire-Spread-Dataset)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Unsupported | Provides no usable elevation layer. |
| Slope | Unsupported | Provides no usable slope layer. |
| Vegetation density | Partial | Landsat and vegetation attributes support cover proxies. |
| Moisture | Partial | Weather and soil attributes can support proxies. |
| Wind | Unsupported | Provides no wind information. |
| Changing weather | Partial | Weather variables listed; inspect cadence. |
| Ignition prediction | Partial | Earliest available detections provide event context with uncertain ignition timing. |
| Fire propagation | Partial | Supports the documented source horizon with observation or model uncertainty. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Use at source scale only on events independent of training and tuning. |

## Preprocessing strategy

Use pre-issue imagery and maintain separate Landsat and weather support. Match fire IDs and overlap with D02 and H02.

## Training integration

Benchmark native daily segmentation with masked Dice/BCE and event IoU and burned-area bias.

## Advantages and limitations

Regional shift, uncertain source support and separate licensing checks limit use at target cadence.

## Final selection decision

**Reserve**. Reconsider for a provincial transfer comparison with a verified sample and disjoint event list.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Region, years, inputs and DOI | Author repository | [Source](https://github.com/BEEILAB/Wildfire-Spread-Dataset) | README and Citation | 2026-12-20 (IST) | Author-maintained repository — Verified from repository |
