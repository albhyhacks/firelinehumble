# C01 — Google Wildfire ConvLSTM data

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | C01 |
| Official name or proposed name | Google Wildfire ConvLSTM data |
| Developer or publisher | Burge, Bonanni, Hu and Ihme; Google Research |
| Original publication | [Recurrent Convolutional Deep Neural Networks for Modeling Time-Resolved Wildfire Spread Behavior](https://arxiv.org/abs/2210.16411) |
| Release date | 2022 paper |
| Current verified version | Repository data distribution; immutable data release Not verified |
| Geographical coverage | Controlled scenarios and California terrain in published work |
| Dataset category | Fire propagation |
| Selection priority | Primary external short-term pretraining |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Pretrain sequential spread prediction with simulated FARSITE data under defined fuel, terrain, moisture and wind conditions. Evaluate held-out FARSITE sequences as emulator tests.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 30 m |
| Native temporal resolution | 15-minute simulated transitions |
| Spatial grid dimensions | 126 × 126 for published model input |
| Physical geographical extent | 3.78 km × 3.78 km for a 126 × 126 sample at 30 m |
| Coordinate reference system | Not verified |
| Number of samples | 289 output times per original 72-hour simulation; serialized window count Not verified |
| Number of scenarios or historical events | 30,000 simulations across the three paper datasets; download variant membership to verify |
| Historical coverage | Not verified |
| Number of channels | 17 model-input channels in paper; variant TFRecord schema to inspect |
| Data types | Continuous fields plus a discrete fuel model index |
| File formats | Sharded TFRecord |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One nonempty shard from a chosen variant |
| Estimated processed size | Not verified |
| Recommended Python libraries | tensorflow, numpy, rasterio if georeferencing supplied |

## Data structure

The paper trims one boundary cell per edge from the 128 × 128 simulation grid. Its 17 channels are three burn-fraction/state channels (vegetation, fire_front and scar), wind_east and wind_north, 1/10/100-hour dead-fuel moisture, live herbaceous and woody moisture, canopy cover, height, base and density, directional slope and a fuel model index. Inspect the loader and a decoded sample to resolve paper wording about scar and the actual serialized units. The repository documents sharded TFRecords, static and temporal variants, and loader code. Compare serialized keys, dtypes, target mask/state semantics, sequence length, unit conventions and IDs against the exact variant loader before concatenating records.

## Dataset access

Use the documented public Cloud Storage path gs://wildfire_conv_lstm/data and repository README listing instructions. Pin a listing plus object generation and checksums if exposed, then fetch one nonempty training shard and run the publisher parser. The author’s example is california_wn/00/real_wn_test_temporal.tfr-00164-of-00165; use it for parsing only and keep published test data out of training. Use paper figures for visual reference. Verify cloud quota and access with a listing request before budgeting bulk transfer.

**Dataset terms.** Dataset-specific distribution terms Not verified. Code licensing alone does not resolve rights to raw training data and upstream fuels.

[Burge et al. paper](https://arxiv.org/pdf/2210.16411) · [Google Research repository](https://github.com/google-research/google-research/tree/master/wildfire_conv_lstm)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Unsupported | Provides no usable elevation layer. |
| Slope | Supported | Paper includes directional slope inputs. |
| Vegetation density | Partial | Fuel classifications support fuel and vegetation proxies. |
| Moisture | Partial | Simulated fuel-moisture input; check variable definitions against target fuel moisture. |
| Wind | Supported | Published model uses wind inputs; verify feature units and convention per loader. |
| Changing weather | Unsupported | Source generation holds parameters constant over time within a case. |
| Ignition prediction | Unsupported | Initialized simulation cases provide no regional occurrence labels. |
| Fire propagation | Partial | Supports the documented source horizon with observation or model uncertainty. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Unsupported | FARSITE targets validate simulator emulation at 15 minutes only. |

## Preprocessing strategy

Preserve native 15-minute supervision. Harmonize units and fuel categories with unknown masks. Either pretrain on native patches and adapt spatial scale later, or area-aggregate to roughly 38 × 38 target-resolution cells with edge coverage. Keep target-grid patches at the same physical footprint and learn the full-domain rollout with C03; use overlap and a halo when tiling. Assign source shards to splits by scenario and parent landscape; never mix overlapping windows across splits.

## Training integration

Encoder–decoder ConvLSTM or temporal U-Net with [B,T,H,W,C] input and [B,H,W,1] newly burned output. Train masked BCE or Dice, stratify by active fronts and evaluate IoU, growth error and multi-step drift. Fine-tune at 100 m and 10 minutes using C03 and a separate target head. A 126 × 30 m sample spans 3.78 km; stretching the sample to 6.4 km alters scale.

## Advantages and limitations

Source fire states are simulated and different from an observed historical burn. FARSITE, regional fuels, extent, weather and 15-minute targets differ from FIRELINE. Resampling targets through time would create derived states only.

## Final selection decision

**Primary training candidate**. The 15-minute supervised sequence format supports closer-horizon representation learning than daily sources, subject to acquisition and licence checks.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Simulation method, horizon, tensor and inputs | Burge et al. paper | [Source](https://arxiv.org/pdf/2210.16411) | Data, model and appendix | 2026-12-20 (IST) | Official publication — Verified from publication |
| Cloud Storage access and TFRecord sharding | Google Research repository | [Source](https://github.com/google-research/google-research/tree/master/wildfire_conv_lstm) | Data and model checkpoints | 2026-12-20 (IST) | Author-maintained repository — Verified from repository |

## Acquisition record — 2026-12-20

The local pilot under **google_wildfire_convlstm/local/** contains eight temporal training shards and eight paired configuration/normalization files (**309,626,522 bytes**). Two training shards were selected in each of folds 00 and 01 for the California WindNinja and multiple-fuel variants, covering both geographic terrain and controlled fuel cases. Publisher MD5 and all TFRecord CRC32C checks passed. **428 windows** decoded into Float64 inputs [8,126,126,17] and labels [8,126,126,1]. All records carry the provider training tag. Retain variant, fold and fire ID, and group repeated fire IDs across folds within a variant. Input footprints and target intervals retain 30 m and 15-minute source support.

Use this for a loader and synthetic pretraining pilot. Fine-tune on separately generated target-domain 100 m, 10-minute sequences. The [authors’ public download instructions](https://github.com/google-research/google-research/tree/master/wildfire_conv_lstm) describe access for the supplied workflow. Data redistribution rights remain unverified, so the original shards and metadata stay local.

See the [acquisition inventory and file manifest](../../ACQUIRED_DATA.md#file-manifest) for per-file sizes and SHA-256 values.
