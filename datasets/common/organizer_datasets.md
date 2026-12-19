# A01 — Organizer-provided core datasets

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | A01 |
| Official name or proposed name | Organizer-provided core datasets |
| Developer or publisher | Event organizers |
| Original publication | Not verified |
| Release date | Not verified |
| Current verified version | Not verified |
| Geographical coverage | Organizer-designated competition domain pending |
| Dataset category | Common |
| Selection priority | Required before target acceptance |
| Verification status | Project requirement verified from supplied specification; files and schema pending. |

## Purpose

Authoritative inputs for the simulation, ignition and propagation features, exposure and operational scenarios. Organizer layers and constraints take precedence. The competition fixtures and derived artifacts already present in the repository need traceable provenance before being identified as organizer data.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Not verified |
| Native temporal resolution | Not verified |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Not verified |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | Not verified |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | Not verified |
| Estimated processed size | Not verified |
| Recommended Python libraries | Not verified |

## Data structure

Inventory every delivered asset, actual filename, format, layer or column, shape, extent, CRS and vertical datum, timestamp and time zone, cadence, units, encoding, NoData and QA. Identify vegetation and fuel semantics, moisture type, wind convention, weather lead time, fire label definitions, event IDs, deployable unit types, movement rules, capacity, consumption and cooldown. Confirm AOI boundaries, timestamps, validation rights and any official splits with organizers.

## Dataset access

Request the official manifest, issue/version date, accessible delivery path, schema or data dictionary, checksum list, terms, attribution and redistribution restrictions. Compare the manifest to locally received files before opening a representative item from every family. API, authentication and preview details are pending.

**Dataset terms.** Not verified. Obtain authorized scope for local use, training, derivatives, demos and redistribution.

External repository, download, DOI and preview have no verified listing for this project dataset.

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Unverified | Inspect the organizer specification and representative files against this requirement. |
| 100 m spacing | Unverified | Inspect the organizer specification and representative files against this requirement. |
| 10-minute cadence | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Elevation | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Slope | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Vegetation density | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Moisture | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Wind | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Changing weather | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Ignition prediction | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Fire propagation | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Vulnerable region identification | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Multi-agent coordination | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Resource optimization | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Offline operation | Unverified | Inspect the organizer specification and representative files against this requirement. |
| Independent model validation | Unverified | Inspect the organizer specification and representative files against this requirement. |

## Preprocessing strategy

Build a schema mapping and reconcile CRS, time, units, duplicates and aliases before substituting external supplements. Preserve organizer originals and issue an exceptions report for conflicting or missing layers. When a mandatory field is absent record its impact and the agreed fallback.

## Training integration

Input contract is proposed as static [64,64,Cs] plus dynamic [T,64,64,Cd] with validity masks, UTC timestamps and 100 m affine metadata. Assign historical event labels only after QA. For units, validate action masks and field units against supplied capacities and rules. Existing importer settings are examples for interface work.

## Advantages and limitations

The mandatory requirement is clear. File types, counts, sizes, region, historic labels, unit speeds, capacities and cooldown periods require delivery and inspection.

## Final selection decision

**Mandatory**. The official project specification requires use of the organizer inputs. Acquisition is the first dependency for target-domain acceptance.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Requirements, scope and current dependency | FIRELINE requirement mapping | [Project requirements](../REQUIREMENT_MAPPING.md) | Project contract and organizer intake | — | Project specification and proposed design; provider files pending |

## Acquisition record — 2026-12-20

The official statement also promises supplementary historical wildfire data from the organizers. No organizer delivery manifest or core/historical assets were available in this acquisition pass. The Ooty/Nilgiris pilot is a working geography from the prior acquisition audit. Verify official AOI, historical labels, environment and operational rules when the package arrives.
