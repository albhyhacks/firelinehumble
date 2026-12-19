# F01 — FIRELINE generated multi-agent scenarios

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | F01 |
| Official name or proposed name | FIRELINE generated multi-agent scenarios |
| Developer or publisher | FIRELINE project |
| Original publication | Not verified |
| Release date | Proposed |
| Current verified version | Not generated |
| Geographical coverage | Organizer simulation domain |
| Dataset category | Multi-agent coordination |
| Selection priority | Build after organizer operations intake |
| Verification status | Project design only; no dataset files available for inspection. |

## Purpose

Generate simulated operational states and actions for multiple firefighting units. Use A01 capacities, cooldown and movement limits, terrain/weather, A06 routing and C03-compatible fire states. Consider rule-based agents and constrained optimization before reinforcement learning.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 100 m environment plus unit trajectories |
| Native temporal resolution | 10-minute decisions with optional substep action logs |
| Spatial grid dimensions | 64 × 64 plus variable number of units |
| Physical geographical extent | 6.4 km × 6.4 km |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Not verified |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | Proposed NPZ/NPY and Parquet or JSONL |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One deterministic replay with multiple units |
| Estimated processed size | Not verified |
| Recommended Python libraries | numpy, pandas, networkx |

## Data structure

Proposed records include scenario_id, timestamp, unit_id, position, movement/action eligibility, remaining capacity, cooldown state, fire front, weather, allocation, travel, consumption, action result and invalid-action reason. Distinguish current observation and simulator-latent state; preserve checkpoint and policy versions.

## Dataset access

Use local simulator replay after organizer constraints and movement semantics are accepted. Publish manifest and offline trace summaries. No historical archive or external API is assumed.

**Dataset terms.** Pending organizer permissions for operational inputs and derived traces.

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
| Multi-agent coordination | Supported | Design represents coordination state, actions, feasibility and outcomes. |
| Resource optimization | Partial | Agent traces can feed paired intervention evaluation. |
| Offline operation | Supported | Design uses cached inputs and local generation. |
| Independent model validation | Unsupported | Shared simulator labels cannot independently establish physical validity. |

## Preprocessing strategy

Validate reachable destinations, unit consistency, depletion accounting, cooldown, synchronized transitions and deterministic logging. Normalize units explicitly and retain constraint violations for diagnostics. Split by full scenario and environment family, grouping all policies and overlapping state paths.

## Training integration

Rule-based dispatch is a baseline. Compare constrained assignment or planning with action masks over [T,U,F] and grid state [T,64,64,C]. If RL adds value, log action masks, behavior policy, reward decomposition, initial seeds and unseen test scenarios. Measure valid actions, response latency, conflict rate, coordination efficiency, travel and resource cost.

## Advantages and limitations

Simulation rules, resource assumptions and lack of historical firefighting traces limit realism. Values for movement speeds, capacities and cooldowns remain organizer-dependent.

## Final selection decision

**Proposed generated dataset**. Generated traces allow controlled tests of coordination behavior under explicit operational constraints.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Requirements, scope and current dependency | FIRELINE requirement mapping | [Project requirements](../../REQUIREMENT_MAPPING.md) | Project contract and organizer intake | — | Proposed design; generation and validation pending |
