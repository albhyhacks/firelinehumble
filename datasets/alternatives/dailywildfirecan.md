# H02 — DailyWildfireCAN

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H02 |
| Official name or proposed name | DailyWildfireCAN |
| Developer or publisher | Mila Applied Research Team |
| Original publication | Not verified |
| Release date | Not verified |
| Current verified version | Dataset card main; pin revision |
| Geographical coverage | Canada |
| Dataset category | Alternatives |
| Selection priority | Conditional next-day benchmark |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Canadian next-day newly burned segmentation benchmark with multi-temporal and mono-temporal splits.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 90 m |
| Native temporal resolution | 24 hours |
| Spatial grid dimensions | 256 × 256 |
| Physical geographical extent | 23.04 × 23.04 km per tile |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | 2,440 fires greater than 500 ha |
| Historical coverage | 2017–2024 |
| Number of channels | 33 input features |
| Data types | Not verified |
| File formats | HDF5 per fire, NPZ samples and TAR sample packages |
| Compression formats | TAR packaging; compression varies by member |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Over 600 GB repository; mono-temporal 150.7 GB and multi-temporal 363.5 GB |
| Smallest practical downloadable subset | Representative sample directory; 2.6 GB smallest packaged split (mono test_hard) |
| Estimated processed size | Not verified |
| Recommended Python libraries | huggingface_hub, h5py, numpy, torch |

## Data structure

Card lists raw_data/fire_data with per-fire HDF5, representative_sample, mono_temporal_samples and multi_temporal_samples. Inspect 33 features, masks, CRS attributes and fire IDs.

## Dataset access

Pin the Hugging Face revision and use path filtering for representative_sample. Check per-file metadata before fetching a split. A direct GitHub request initially failed; a subsequent indexed view confirmed the author repository.

**Dataset terms.** CC BY-NC-SA 4.0 for original and eligible adapted content. Attribute creators, respect noncommercial and share-alike terms and follow upstream licences for third-party assets.

[Hugging Face card](https://huggingface.co/datasets/DailyWildfireCAN/DailyWildfireCAN) · [arXiv](https://arxiv.org/abs/2611.14207) · [GitHub repository](https://github.com/hagerradi/DailyWildFireCAN)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Partial | Topography modalities are available. |
| Slope | Partial | Verify topographic derivative schema and units. |
| Vegetation density | Partial | Vegetation and forest structure represent vegetation context. |
| Moisture | Partial | Inspect moisture covariates before use. |
| Wind | Partial | Confirm wind unit and convention in meteorology fields. |
| Changing weather | Partial | Daily weather suitable for next-day context. |
| Ignition prediction | Partial | Earliest available detections provide event context with uncertain ignition timing. |
| Fire propagation | Partial | Supports the documented source horizon with observation or model uncertainty. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Use at source scale only on events independent of training and tuning. |

## Preprocessing strategy

Crop in metres, retain daily labels and compare Canadian fire ID, footprint/date and data lineage with D02 before training or evaluating. Group all patches by event.

## Training integration

Start with daily segmentation [B,T,H,W,33] and a newly burned mask. Compare persistence, IoU and PR-AUC by event and published domain split.

## Advantages and limitations

Very large transfer, Canadian large-fire selection and daily cadence. The card explicitly includes CFSDS yearly CSVs as-is; overlap is a concrete data-lineage risk in 2017–2021.

## Final selection decision

**Conditional alternative**. Reconsider for a dedicated daily task after sample and overlap checks pass.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Resolution, counts, archive sizes and representative sample | Hugging Face card | [Source](https://huggingface.co/datasets/DailyWildfireCAN/DailyWildfireCAN) | Overview, Quick start, raw data and License | 2026-12-20 (IST) | Product metadata inspection — Verified from published metadata |
| Original benchmark paper | arXiv | [Source](https://arxiv.org/abs/2611.14207) | Dataset and appendix | 2026-12-20 (IST) | Official publication — Verified from publication |
| Author loader and generated NPZ schema | GitHub repository | [Source](https://github.com/hagerradi/DailyWildFireCAN) | README and Samples Generation; verified through indexed view | 2026-12-20 (IST) | Author-maintained repository — Verified from repository |
