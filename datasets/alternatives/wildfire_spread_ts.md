# H03 — WildfireSpreadTS

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H03 |
| Official name or proposed name | WildfireSpreadTS |
| Developer or publisher | Gerard, Zhao and Sullivan; KTH |
| Original publication | [NeurIPS data paper](https://papers.nips.cc/paper_files/paper/2023/file/ebd545176bdaa9cd5d45954947bd74b7-Paper-Datasets_and_Benchmarks.pdf) |
| Release date | 2023-10-25 |
| Current verified version | v1.0 |
| Geographical coverage | United States |
| Dataset category | Alternatives |
| Selection priority | Reserve daily benchmark |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Next-day spread using full event series of active fire, fuel, terrain and weather.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 375 m fire-mask reference; effective covariate support varies |
| Native temporal resolution | Daily |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | 13,607 images |
| Number of scenarios or historical events | 607 |
| Historical coverage | January 2018–October 2021 |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | GeoTIFF; HDF5 conversion supplied |
| Compression formats | ZIP |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | 48.4 GB ZIP plus 7.8 MB documentation |
| Smallest practical downloadable subset | Documentation PDF; published data ZIP |
| Estimated processed size | Not verified |
| Recommended Python libraries | rasterio, h5py, torch |

## Data structure

Catalog lists WildfireSpreadTS.zip with GeoTIFFs and a documentation PDF. Inspect class coding, masks, band layout and event keys before conversion.

## Dataset access

Use Zenodo 10.5281/zenodo.8006177 and author loader. Initial direct open failed; indexed Zenodo listing provided metadata and sizes.

**Dataset terms.** CC BY 4.0 per paper. Cite authors and DOI, link terms, indicate modifications and verify third-party layers.

[Zenodo](https://zenodo.org/records/8006177) · [NeurIPS paper](https://papers.nips.cc/paper_files/paper/2023/file/ebd545176bdaa9cd5d45954947bd74b7-Paper-Datasets_and_Benchmarks.pdf) · [Author repository](https://github.com/SebastianGer/WildfireSpreadTS)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Partial | Terrain covariates supplied. |
| Slope | Partial | Verify terrain derivative channels. |
| Vegetation density | Partial | Fuel attributes provide vegetation context. |
| Moisture | Partial | Weather or fuel covariates can support proxies. |
| Wind | Partial | Wind context within weather fields; verify units. |
| Changing weather | Partial | Time series cover changing weather at daily task cadence. |
| Ignition prediction | Partial | Earliest available detections provide event context with uncertain ignition timing. |
| Fire propagation | Partial | Supports the documented source horizon with observation or model uncertainty. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Use at source scale only on events independent of training and tuning. |

## Preprocessing strategy

Group all windows by event before converting to HDF5. Preserve observation masks and dates.

## Training integration

Compare temporal segmentation against persistence with event PR-AUC and daily IoU.

## Advantages and limitations

48.4 GB transfer, US shift and daily satellite fire targets limit current scope.

## Final selection decision

**Reserve**. Reconsider for daily benchmarks or label-quality comparisons when storage and event independence permit.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Version, coverage, counts and size | Zenodo | [Source](https://zenodo.org/records/8006177) | Description, Documentation and Files | 2026-12-20 (IST) | Dataset manifest or archive listing — Verified from provider listing |
| Data licence and experimental design | NeurIPS paper | [Source](https://papers.nips.cc/paper_files/paper/2023/file/ebd545176bdaa9cd5d45954947bd74b7-Paper-Datasets_and_Benchmarks.pdf) | Dataset and Conclusion | 2026-12-20 (IST) | Official publication — Verified from publication |
| Loader and conversion instructions | Author repository | [Source](https://github.com/SebastianGer/WildfireSpreadTS) | README | 2026-12-20 (IST) | Author-maintained repository — Verified from repository |
