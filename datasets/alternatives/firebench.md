# H07 — FireBench simulation benchmark

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H07 |
| Official name or proposed name | FireBench simulation benchmark |
| Developer or publisher | Wang et al. and FireBench collaborators |
| Original publication | [Competition publication](https://doi.org/10.1029/2026JH001425) |
| Release date | 2026-09-19 competition publication |
| Current verified version | Package revision Not verified |
| Geographical coverage | Idealized grassland |
| Dataset category | Alternatives |
| Selection priority | Reserve fine-scale simulator study |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Assess controlled wind and slope sensitivity or benchmark short-horizon autoregression in idealized cases.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Competition data extracted from 1 m × 1 m × 0.5 m LES mesh |
| Native temporal resolution | 1 second for competition |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | 1,500 m × 250 m extracted slice |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Not verified |
| Number of channels | Three varying fields plus setup quantities described |
| Data types | Not verified |
| File formats | Not verified |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One competition case; availability depends on distribution |
| Estimated processed size | Not verified |
| Recommended Python libraries | numpy, xarray, torch |

## Data structure

Competition input includes along-slope velocity, potential temperature and fire-line indicator. Distinguish these selected fields from full 3D LES. Inspect selected package formats and missing values.

## Dataset access

The DOI resolver did not open in the research interface; the publisher page was indexed. See its availability statement, BLASTNet for the LES slices and the FireBench Zenodo community for the smallest eligible package.

**Dataset terms.** Confirm data-package terms independently of the paper and any code licence.

[Wiley/AGU paper](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2026JH001425) · [BLASTNet](https://blastnet.github.io/firebench_wildfire_les) · [DOI endpoint](https://doi.org/10.1029/2026JH001425)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Unsupported | Provides no usable elevation layer. |
| Slope | Supported | Slope varies across simulation cases. |
| Vegetation density | Partial | Idealized grassland fuel only. |
| Moisture | Unsupported | Provides no usable moisture layer. |
| Wind | Supported | Wind regime and velocity fields in the simulation. |
| Changing weather | Partial | Simulated flow and temperature are simplified case forcing. |
| Ignition prediction | Unsupported | Has no occurrence labels for ignition modelling. |
| Fire propagation | Partial | Simulated fire-line forecasts at fine scale. |
| Vulnerable region identification | Unsupported | Provides no hazard or exposure evidence for this task. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Unsupported | Supplies no independent wildfire outcome labels. |

## Preprocessing strategy

Preserve native time/scale and keep simulation setup families separate. Compare physically matched metrics rather than mapping second-scale outputs directly to the target.

## Training integration

Use a separate autoregressive segmentation/regression baseline and withheld configuration MSE/IoU. Compare trends against simulation only.

## Advantages and limitations

Idealized grassland, limited extent, synthetic outcomes and computational demand.

## Final selection decision

**Reserve**. Reconsider for a focused fire-physics sensitivity study after sample and scale checks.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Mesh, fields, horizon and slice | Wiley/AGU paper | [Source](https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2026JH001425) | Section 2.1 and Availability | 2026-12-20 (IST) | Official publication — Verified from publication |
| Competition LES slice inventory | BLASTNet | [Source](https://blastnet.github.io/firebench_wildfire_les) | Cases and downloads | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| Direct resolver unavailable | DOI endpoint | [Source](https://doi.org/10.1029/2026JH001425) | Access attempt | — | Unverified external claim or inaccessible endpoint — Unverified; verification attempt 2026-12-20 (IST) |
