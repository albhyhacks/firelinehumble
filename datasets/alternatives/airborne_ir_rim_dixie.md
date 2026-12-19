# H12 — Airborne Infrared Perimeters of the Rim Fire (2013) and Dixie Fire (2021)

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | H12 |
| Official name or proposed name | Airborne Infrared Perimeters of the Rim Fire (2013) and Dixie Fire (2021) |
| Developer or publisher | Benjamin Hatchett, Colorado State University; NIFC incident archives |
| Original publication | [Consistency in Pyrocartography Starts With Color](https://doi.org/10.5194/gc-8-167-2025) |
| Release date | 2025-05-23 |
| Current verified version | Version 1 |
| Geographical coverage | California, USA |
| Dataset category | Alternatives |
| Selection priority | Reserve perimeter checks |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Compare airborne infrared perimeter sequences with simulated spatial extent at survey windows.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Flight-derived perimeter geometries; variable support |
| Native temporal resolution | Irregular flight snapshots |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Rim and Dixie |
| Historical coverage | 2013 and 2021 incident windows |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | Shapefiles converted from source KMZ |
| Compression formats | Two ZIP archives |
| Individual file size range | Published incident ZIPs 2.0–25.7 MB |
| Typical individual file size | Not verified |
| Complete dataset size | 27.8 MB total listed compressed |
| Smallest practical downloadable subset | RimFire_2013_perimeters.zip (2.0 MB) or one flight if separately available |
| Estimated processed size | Not verified |
| Recommended Python libraries | geopandas, shapely, pyproj |

## Data structure

The archive lists RimFire_2013_perimeters.zip and DixieFire_2021_perimeters.zip. The curator converted agency KMZ to Shapefile and retained source names. Inspect survey/processing timestamps, CRS, flight coverage flags and incident IDs.

## Dataset access

Use Zenodo 10.5281/zenodo.15492982 and provider-linked incident archive routes. Review preview and confirm each subset’s permissions.

**Dataset terms.** Check archive and underlying incident data terms.

[Zenodo](https://zenodo.org/records/15492982)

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
| Ignition prediction | Unsupported | Historical perimeters supply progression rather than onset labels. |
| Fire propagation | Partial | Supports the documented source horizon with observation or model uncertainty. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Independent time-window shape check when both fires and lineage are held out. |

## Preprocessing strategy

Validate topology and survey intervals. Mask missing portions and check California event overlap across other collections.

## Training integration

Use perimeter IoU, boundary distance and area residual at observed times with uncertainty. Evaluate held-out incidents only.

## Advantages and limitations

Two selected events and irregular coverage limit independence, generalization and arrival precision.

## Final selection decision

**Reserve**. Reconsider when a small external shape and observation-window benchmark is valuable.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Event scope and incident sources | Zenodo | [Source](https://zenodo.org/records/15492982) | Description, archive links, versions and Files | 2026-12-20 (IST) | Dataset manifest or archive listing — Verified from provider listing |
