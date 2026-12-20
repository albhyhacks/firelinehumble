# C03 — FIRELINE target-domain synthetic propagation dataset

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | C03 |
| Official name or proposed name | FIRELINE target-domain synthetic propagation dataset |
| Developer or publisher | FIRELINE project |
| Original publication | Not verified |
| Release date | Proposed |
| Current verified version | Not generated |
| Geographical coverage | Organizer domain plus approved landscape scenario variations |
| Dataset category | Fire propagation |
| Selection priority | Primary target-domain build |
| Verification status | Project design only; no dataset files available for inspection. |

## Purpose

Generate full-domain sequences with a versioned physics-based simulator and organizer environmental inputs. Vary initial ignition count/location, moisture, vegetation, wind, weather and terrain; run no-suppression sequences for clean propagation supervision and track any interventions under F01.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 100 m design |
| Native temporal resolution | 10-minute simulated transitions |
| Spatial grid dimensions | 64 × 64 |
| Physical geographical extent | 6.4 km × 6.4 km per scenario |
| Coordinate reference system | Not verified |
| Number of samples | Proposed 3,600–18,000 transitions if 36 per scenario |
| Number of scenarios or historical events | Proposed 100–500 complete scenarios at about six hours each |
| Historical coverage | Not verified |
| Number of channels | Proposed 10 Float32 environmental channels and fire/validity masks; final schema pending |
| Data types | Float32 continuous inputs, categorical UInt8 state or masks |
| File formats | Proposed NPY or NPZ; metadata JSON and manifest |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | Generate one complete pilot scenario locally |
| Estimated processed size | Estimated 317.97–1,589.84 MiB of uncompressed payload under the acquisition guide assumptions |
| Recommended Python libraries | numpy, scipy, pandas, optionally rasterio and torch |

## Data structure

Proposed arrays are static [64,64,Cs], dynamic [36,64,64,Cd], states [37,64,64] (including time zero) and transition masks [36,64,64]. Record types for elevation, slope, aspect, vegetation density, fuel properties, moisture, temperature, humidity, U and V plus current fire state. Preserve NoData, initial conditions, elapsed time, UTC origin where meaningful, and simulator version/parameters/seed. Use a validated configurable physics engine, with the existing FIRELINE engine as a candidate once directional, fuel, moisture, conservation and reproducibility checks pass. Train on newly burned cells and next fire state. Conditional spread probabilities require repeated comparable realizations or a probabilistic simulator target.

## Dataset access

Run the accepted local simulator against checked organizer forcing and documented scenario seeds. Existing repository simulation and synthetic-map paths establish integration points; they do not establish that this dataset has been generated. Inspect representative state or perimeter overlays offline.

**Dataset terms.** Pending team and organizer approval of derivative use. Capture the engine terms and every input’s lineage before publishing outputs.

External repository, download, DOI and preview have no verified listing for this project dataset.

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Supported | Design specifies a 64 × 64 array; implementation gate remains open. |
| 100 m spacing | Supported | Design fixes cell size at 100 m. |
| 10-minute cadence | Supported | Design specifies 10-minute simulation timestamps. |
| Elevation | Partial | Inherited from the organizer terrain or the documented fallback. |
| Slope | Partial | Derived from the accepted terrain with a versioned gradient method. |
| Vegetation density | Partial | Inherits an approved density layer or labelled proxy. |
| Moisture | Partial | Inherits organizer moisture or a documented proxy and assumptions. |
| Wind | Partial | Uses organizer vectors or controlled weather inputs. |
| Changing weather | Partial | Uses a timestamped forcing series or scripted variation. |
| Ignition prediction | Unsupported | Has no occurrence labels for ignition modelling. |
| Fire propagation | Partial | Contains simulated progression from the chosen engine. |
| Vulnerable region identification | Partial | Can supply simulated hazard fields. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Supported | Design uses cached inputs and local generation. |
| Independent model validation | Unsupported | Shared simulator labels cannot independently establish physical validity. |

## Preprocessing strategy

Validate grid, masks and environmental ranges, use metres and SI wind consistently, align weather and simulation timestamps, verify deterministic replay and monotone burned set, and keep valid/control masks. Before producing windows, split complete scenarios into a proposed 70/15/15 train/validation/test allocation by landscape and weather/ignition family, with seed families and sibling variants kept together. Reserve a novel environment stress split with dedicated test seeds where viable.

## Training integration

Start with persistence and a simple spatial transition baseline. Use a compact U-Net or ConvLSTM on [B,T,64,64,C] with a 10-minute [B,64,64,1] target and valid domain mask. Compare masked BCE plus Dice, novel-front PR-AUC, IoU, area error and rollout stability. Use C01 and C02 for transfer only after establishing an in-domain baseline.

## Advantages and limitations

Six hours and 100–500 scenarios are engineering proposals. Results depend on landscape diversity and simulator error. Synthetic labels and held-out seeds test emulation/generalization within a simulated system; physical evaluation needs D01 or independent observations.

## Final selection decision

**Proposed generated dataset**. Exercises the exact target grid and time step with organizer inputs. Acceptance depends on simulator QA, source rights, scenario coverage and independent validation plans.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Requirements, scope and current dependency | FIRELINE requirement mapping | [Project requirements](../../REQUIREMENT_MAPPING.md) | Project contract and organizer intake | — | Proposed design; generation and validation pending |
