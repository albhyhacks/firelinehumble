# C02 — Sim2Real-Fire, mini first

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | C02 |
| Official name or proposed name | Sim2Real-Fire, mini first |
| Developer or publisher | Li et al.; Tianjin University and collaborators |
| Original publication | [Sim2Real-Fire](https://doi.org/10.52202/079017-0045) |
| Release date | NeurIPS 2024 |
| Current verified version | Public mini link; package revision Not verified |
| Geographical coverage | Worldwide per publication; mini geography Not verified |
| Dataset category | Fire propagation |
| Selection priority | Complementary external spread transfer |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Use mini first to evaluate multimodal feature fusion. Simulated sequences support training; the paper separately prepared real-world scenarios with annotated fire regions for testing. Historical labels remain derived or annotated and need source-level temporal checks.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Nominal 30 m per paper; confirm each modality |
| Native temporal resolution | Nominal hourly progression per paper; verify timestamps and interpolation |
| Spatial grid dimensions | Six 256 × 256 resized training frames in supplement; native mini grid Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | About 1 million simulated and 1,000 real-world scenarios reported for full study; mini counts Not verified |
| Historical coverage | Paper comparison lists 2013–2023; mini coverage Not verified |
| Number of channels | Five modality families; exact serialized band count Not verified |
| Data types | Categorical fuel/vegetation, numerical terrain/weather, binary segmentation targets |
| File formats | Not verified |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | Mini package or one scenario if separately exposed; bytes Not verified |
| Estimated processed size | Not verified |
| Recommended Python libraries | numpy, rasterio, pandas, torch |

## Data structure

Five families are topography (elevation, slope, aspect), vegetation, surface fuel and canopy properties, sequential weather (temperature, RH, precipitation, wind and cloud), and imagery with fire masks. The supplement’s 256 × 256 figure describes model resize. Mini layout, actual filenames, extensions, CRS, arrays, missingness, original timestamp files and physical extent remain unverified.

## Dataset access

Follow the mini OneDrive link in the author README. The direct link did not open in the research interface. Confirm anonymous access or account requirement and list file sizes before downloading. Inspect one simulated and one historical scenario if offered, compare contents with the paper and check which modalities and labels mini retains. Paper figures offer an alternative preview.

**Dataset terms.** Authors’ supplement states Apache-2.0 for linked dataset and resources. Confirm the mini bundle notices and underlying satellite/fuel asset terms before redistribution; retain licence and notices where applicable.

[Author repository](https://github.com/TJU-IDVLab/Sim2Real-Fire) · [Author README mini access entry](https://github.com/TJU-IDVLab/Sim2Real-Fire#sim2real-fire-dataset) · [NeurIPS paper](https://papers.nips.cc/paper_files/paper/2024/file/02e978a2cc9a1d0d4376a7deb01db612-Paper-Datasets_and_Benchmarks_Track.pdf) · [NeurIPS supplement](https://papers.nips.cc/paper_files/paper/2024/file/02e978a2cc9a1d0d4376a7deb01db612-Supplemental-Datasets_and_Benchmarks_Track.pdf)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Supported | Publication lists elevation. |
| Slope | Supported | Publication lists slope and aspect. |
| Vegetation density | Partial | Vegetation cover and types describe cover rather than direct mass. |
| Moisture | Partial | Relative humidity and fuel descriptors support proxies; direct fuel moisture requires inspection. |
| Wind | Supported | Publication lists wind speed and direction. |
| Changing weather | Supported | Publication describes sequential weather. |
| Ignition prediction | Unsupported | The forecasting/backtracking benchmark provides no observed target-domain ignition exposure. |
| Fire propagation | Partial | Supports the documented source horizon with observation or model uncertainty. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Use at source scale only on events independent of training and tuning. |

## Preprocessing strategy

Preserve units and cadence, quality-mask weather and imagery, and keep simulated and historical tracks separately manifest-listed. Test whether timestamp gaps or visibility are filled and retain observed-vs-derived flags. Harmonize feature families without future imagery. Group by parent observation/landscape, event and simulator configuration before splitting.

## Training integration

Use an hourly temporal U-Net or compact encoder with [B,T,H,W,C] and masked BCE/Dice on [B,H,W,1]. Evaluate hourly IoU, frontier error and area bias on held-out source events. Transfer shared encoders and fit a separate 10-minute head with C03.

## Advantages and limitations

Mini schema, byte count and actual access need confirmation. Source weather, biome and simulator mixture differ from the project AOI; annotations or clear-imagery overlays add uncertainty to historical supervision.

## Final selection decision

**Complementary training candidate**. Complementary multimodal candidate for a controlled mini experiment after inspecting archives and the historical-track lineage.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Distribution route and five modalities | Author repository | [Source](https://github.com/TJU-IDVLab/Sim2Real-Fire) | Sim2Real-Fire Dataset section and mini link | 2026-12-20 (IST) | Author-maintained repository — Verified from repository |
| Mini archive link did not open; package access unverified | Author README mini access entry | [Source](https://github.com/TJU-IDVLab/Sim2Real-Fire#sim2real-fire-dataset) | OneDrive redirect attempt | — | Unverified external claim or inaccessible endpoint — Unverified; verification attempt 2026-12-20 (IST) |
| Nominal spatial and temporal support, feature groups | NeurIPS paper | [Source](https://papers.nips.cc/paper_files/paper/2024/file/02e978a2cc9a1d0d4376a7deb01db612-Paper-Datasets_and_Benchmarks_Track.pdf) | Table 1 and Figures 1–2 | 2026-12-20 (IST) | Official publication — Verified from publication |
| Data licence, training resize and source timing limits | NeurIPS supplement | [Source](https://papers.nips.cc/paper_files/paper/2024/file/02e978a2cc9a1d0d4376a7deb01db612-Supplemental-Datasets_and_Benchmarks_Track.pdf) | Opening note and sections A–C | 2026-12-20 (IST) | Official publication — Verified from publication |

## Acquisition record — 2026-12-20

The [author’s mini link](https://github.com/TJU-IDVLab/Sim2Real-Fire#sim2real-fire-dataset) resolved to a OneDrive HTML folder page in the HTTP check, without a verified file listing, actual package size or obtainable data payload. **No files retained.** Obtain a file-level link or an author mirror with sizes and terms for a simulated and historical sample before selecting the mini. The paper supplement's Apache-2.0 statement is separate from verification of the actual package and upstream assets.
