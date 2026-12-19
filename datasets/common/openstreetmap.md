# A06 — OpenStreetMap regional extracts

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | A06 |
| Official name or proposed name | OpenStreetMap regional extracts |
| Developer or publisher | OpenStreetMap contributors and Foundation; Geofabrik extract publisher |
| Original publication | Not verified |
| Release date | Rolling |
| Current verified version | Pin dated regional PBF snapshot |
| Geographical coverage | Global with variable completeness |
| Dataset category | Common |
| Selection priority | High for movement and exposure |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Supplies roads, settlements, infrastructure and hydrography for route feasibility and exposure. Road density can be an ignition covariate.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Vector geometries; variable positional accuracy |
| Native temporal resolution | Rolling edits; Geofabrik normally updates daily |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | WGS 84 in standard OSM geographic representation |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Not verified |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | OSM XML, PBF and derived vector exports |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | Smallest suitable public Geofabrik extract or vetted AOI extract |
| Estimated processed size | Not verified |
| Recommended Python libraries | pyosmium, geopandas, shapely, networkx |

## Data structure

Preserve node, way and relation identity, geometry and tags. Inspect highway, access, surface, bridge, tunnel, waterway, natural and building tags; missing tags represent unknown attributes. Preserve bridges and topological connectivity during clipping.

## Dataset access

Preview using OpenStreetMap; acquire the smallest appropriate public Geofabrik PBF, keeping download date and listing metadata. Public extracts require no login; full contributor metadata is restricted. Use a dated snapshot appropriate to the historical task and archive it for offline use.

**Dataset terms.** ODbL with OpenStreetMap contributor credit. Check share-alike and produced-work obligations before publishing derived databases or maps.

[OpenStreetMap](https://www.openstreetmap.org/copyright) · [Geofabrik](https://download.geofabrik.de/) · [OpenStreetMap map](https://www.openstreetmap.org/)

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
| Ignition prediction | Partial | Covariate for regional susceptibility; requires separate outcome labels. |
| Fire propagation | Partial | Environmental forcing or static covariate; requires separate fire states. |
| Vulnerable region identification | Partial | Context for hazard or exposure aggregation; requires other layers. |
| Multi-agent coordination | Partial | Tagged roads and barriers support movement and route constraints; unit constraints are external. |
| Resource optimization | Partial | Cost graphs support intervention travel estimates; strategy outcomes are generated. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Unsupported | Supplies no independent wildfire outcome labels. |

## Preprocessing strategy

Repair invalid geometries, deduplicate objects by type and ID, project to metres, clip with a network halo, preserve topology and estimate length or fraction by cell. Model a road or water crossing as uncertain resistance or travel constraint. Field verification or organizer instructions determine passability.

## Training integration

Supply road density and built-up fractions as [64,64,C] covariates; keep a connected graph for planners. Evaluate disconnected routes, travel distance and known access corrections before simulation.

## Advantages and limitations

Mapping intensity varies geographically and over time. A current extract can leak post-event infrastructure. Roads and water are imperfect barriers and a mapped road may be unusable.

## Final selection decision

**Common environmental input**. Provides a practical, versionable geometry source for routing and exposure with realistic limits.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Licence, required attribution and map | OpenStreetMap | [Source](https://www.openstreetmap.org/copyright) | Copyright and License | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| Public extracts, updates and contributor metadata | Geofabrik | [Source](https://download.geofabrik.de/) | OpenStreetMap Data Extracts | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| Map preview | OpenStreetMap map | [Source](https://www.openstreetmap.org/) | Interactive map | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |

## Acquisition record — 2026-12-20

The local file is **openstreetmap/local/ooty.osm**, **8,825,352 bytes**, from the [bounded map API](https://api.openstreetmap.org/api/0.6/map?bbox=76.65,11.36,76.75,11.46). XML parse checks found 40,558 nodes, 2,694 ways and 18 relations, including 1,548 highway tags. This geographic snapshot supports route and exposure inputs at mapped source detail. Verify access and passability separately. The raw extract remains local; use the bounded URL for another copy and record the acquisition date because the live data can change. Credit © OpenStreetMap contributors and follow [ODbL 1.0](https://www.openstreetmap.org/copyright).

See the [acquisition inventory and file manifest](../ACQUIRED_DATA.md#file-manifest) for per-file sizes and SHA-256 values.
