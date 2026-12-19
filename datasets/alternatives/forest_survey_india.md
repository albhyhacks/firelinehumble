# H11 — Forest Survey of India historical forest fire alerts

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H11 |
| Official name or proposed name | Forest Survey of India historical forest fire alerts |
| Developer or publisher | Forest Survey of India |
| Original publication | Not verified |
| Release date | Not verified |
| Current verified version | Portal snapshot |
| Geographical coverage | India |
| Dataset category | Alternatives |
| Selection priority | Regional corroboration |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Cross-check historical alerts in Indian forests and improve regional context when permitted.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Detection points; platform-dependent |
| Native temporal resolution | Sensor observations and alerts |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Portal selector displayed 2004-12-01 through 2025-06-30 |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | Historical export Not verified; FSI documents KML alerts |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One state and short date range |
| Estimated processed size | Not verified |
| Recommended Python libraries | pandas, geopandas, shapely |

## Data structure

Archive search has dates, sensor and state filters. Verify export fields, sensors, coordinate precision and alert-time versus acquisition-time semantics.

## Dataset access

Use official archival search route, check export permissions and ask FSI for stable delivery metadata if required.

**Dataset terms.** Dataset terms Not verified; confirm attribution and redistribution with FSI.

[FSI archive](https://fsiforestfire.gov.in/ArchivalData/Search) · [FSI](https://fsi.nic.in/focus-areas)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Spatial joins produce target-grid context while preserving point or footprint support. |
| 100 m spacing | Unsupported | Point or footprint support does not establish 100 m observational coverage. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Unsupported | Provides no usable elevation layer. |
| Slope | Unsupported | Provides no usable slope layer. |
| Vegetation density | Unsupported | Provides no vegetation-density information. |
| Moisture | Unsupported | Provides no usable moisture layer. |
| Wind | Unsupported | Provides no wind information. |
| Changing weather | Unsupported | Provides no changing weather fields. |
| Ignition prediction | Partial | Earliest available detections provide event context with uncertain ignition timing. |
| Fire propagation | Partial | Alert chronology helps contextualize progression. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Independence depends on sensor and input overlap with FIRMS. |

## Preprocessing strategy

Normalize event timestamps and coordinates and reconcile overlapping FIRMS detections. Preserve duplicate provenance and distinguish administrative alerts.

## Training integration

Integrate into B02 only with coverage and a distinct event lineage, otherwise evaluate corroboration rate by sensor.

## Advantages and limitations

Alert locations and times approximate detections. Source overlap can make apparent corroboration nonindependent.

## Final selection decision

**Reserve**. Reconsider for India-specific validation context if exports can be retrieved and add distinct evidence.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Available date filter and search controls | FSI archive | [Source](https://fsiforestfire.gov.in/ArchivalData/Search) | Search page | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| KML alert dissemination | FSI | [Source](https://fsi.nic.in/focus-areas) | Forest fire management | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
