# H08 — MMFire

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H08 |
| Official name or proposed name | MMFire |
| Developer or publisher | Gerard and Sullivan; KTH |
| Original publication | [Wildfire Spread Scenarios](https://openreview.net/forum?id=E44d5hzEV0) |
| Release date | 2025-12-24 |
| Current verified version | v1 |
| Geographical coverage | LANDFIRE landscapes; exact coverage Not verified |
| Dataset category | Alternatives |
| Selection priority | Reserve uncertainty benchmark |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Study multimodal segmentation when one starting condition has eight simulated outcomes.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Not verified |
| Native temporal resolution | Not verified |
| Spatial grid dimensions | 64 × 64 |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Eight conditional outcomes per input; input count Not verified |
| Historical coverage | Not verified |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | Archive members Not verified |
| Compression formats | ZIP |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | 439.3 MB compressed |
| Smallest practical downloadable subset | Archive preview or one input group if exposed |
| Estimated processed size | Not verified |
| Recommended Python libraries | numpy, torch |

## Data structure

MMFire.zip lists LANDFIRE inputs and SimFire-generated outcomes varying wind direction. Verify arrays, exact units, spacing and horizon from the loader and archive.

## Dataset access

Use Zenodo 10.5281/zenodo.18037549 file preview and linked paper or code. Verify archive checksum before extraction.

**Dataset terms.** Check archive data terms and LANDFIRE source notices.

[Zenodo](https://zenodo.org/records/18037549)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Supported | Uses a 64 × 64 simulation array. |
| 100 m spacing | Unverified | Physical cell spacing depends on inspected metadata. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Partial | LANDFIRE elevation is listed. |
| Slope | Partial | Derivation possible with spacing and elevation metadata. |
| Vegetation density | Partial | Fuel model is a categorical vegetation proxy. |
| Moisture | Unsupported | Provides no usable moisture layer. |
| Wind | Partial | Eight constant direction variants provide artificial conditioning. |
| Changing weather | Unsupported | Provides no changing weather fields. |
| Ignition prediction | Unsupported | Has no occurrence labels for ignition modelling. |
| Fire propagation | Partial | Synthetic alternative outcomes support ambiguity research. |
| Vulnerable region identification | Unsupported | Provides no hazard or exposure evidence for this task. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Unsupported | Supplies no independent wildfire outcome labels. |

## Preprocessing strategy

Assign all eight outcomes of a parent to one split. Record whether direction is known when modelling ambiguity.

## Training integration

Evaluate predictive diversity and mode coverage on held-out parent inputs with [B,64,64,C] feature arrays.

## Advantages and limitations

Authors frame this as an ambiguity benchmark. Simulated wind modes and targets do not represent real event probabilities.

## Final selection decision

**Reserve**. Reconsider for targeted uncertainty diagnostics only.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Grid, simulation method and archive | Zenodo | [Source](https://zenodo.org/records/18037549) | Description and Files | 2026-12-20 (IST) | Dataset manifest or archive listing — Verified from provider listing |
