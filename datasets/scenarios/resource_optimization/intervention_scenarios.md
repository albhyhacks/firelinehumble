# G01 — FIRELINE paired intervention scenario dataset

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | G01 |
| Official name or proposed name | FIRELINE paired intervention scenario dataset |
| Developer or publisher | FIRELINE project |
| Original publication | Not verified |
| Release date | Proposed |
| Current verified version | Not generated |
| Geographical coverage | Organizer simulation domain |
| Dataset category | Resource optimization |
| Selection priority | Build after F01 and policy baselines |
| Verification status | Project design only; no dataset files available for inspection. |

## Purpose

Compare baseline and optimized allocation under identical initial fire, weather, terrain, crews, capacities and time horizon. Bookkeeping supports prioritization and paired attribution of policy effects within the simulator.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 100 m cell support with unit paths |
| Native temporal resolution | 10-minute decisions; timestamps for action and containment definitions |
| Spatial grid dimensions | 64 × 64 |
| Physical geographical extent | 6.4 km × 6.4 km |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Not verified |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | Proposed NPZ state bundle and Parquet outcome table |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One matched baseline/optimized pair with deterministic duplicate replay |
| Estimated processed size | Not verified |
| Recommended Python libraries | numpy, pandas, scipy |

## Data structure

Proposed records link pair_id, scenario_id, environment hash, initial state, strategy, resource state, exogenous seed, actions, consumption, travel, burned area, containment timestamp/status and outcomes. Include no-suppression context where useful and keep policy-specific stochastic seed streams distinct from shared exogenous draws.

## Dataset access

Generate locally after F01 checks, using the experiment runner or an adapter with immutable manifests and trace replay. Review paired outcome summaries and map overlays offline.

**Dataset terms.** Pending input and derivative terms from the organizer and other sources.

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
| Multi-agent coordination | Partial | Uses F01 coordination traces and preserves unit constraints. |
| Resource optimization | Supported | Design captures paired interventions and optimization metrics under controlled conditions. |
| Offline operation | Supported | Design uses cached inputs and local generation. |
| Independent model validation | Unsupported | Shared simulator labels cannot independently establish physical validity. |

## Preprocessing strategy

Share initial state, exogenous weather and keyed random mechanisms indexed independently of action order. Assert pair invariants, keep both policies within the same split, and freeze rule-based baseline and optimized settings before test runs. Censor containment times at the review horizon with an explicit status; log failures.

## Training integration

Use constraints or multiobjective policy scoring over [N,F] scenario summaries and [T,U,F] traces. Evaluate paired burned area, containment distribution and rate, consumption, travel and priority coverage with event/scenario-level confidence intervals. Publish tails and losses along with averages.

## Advantages and limitations

Simulation outcomes reflect engine and policy assumptions, and same seeds alone cannot ensure comparable randomness if branch-dependent draws shift the streams. Results establish prototype strategy performance in its test suite.

## Final selection decision

**Proposed generated dataset**. Paired simulation enables repeatable baseline versus optimized evaluation under the project constraints.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Requirements, scope and current dependency | FIRELINE requirement mapping | [Project requirements](../../REQUIREMENT_MAPPING.md) | Project contract and organizer intake | — | Proposed design; generation and validation pending |
