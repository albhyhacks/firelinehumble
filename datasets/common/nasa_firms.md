# A07 — NASA FIRMS VIIRS active fire detections

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | A07 |
| Official name or proposed name | NASA FIRMS VIIRS active fire detections |
| Developer or publisher | NASA LANCE FIRMS |
| Original publication | Not verified |
| Release date | Rolling |
| Current verified version | Pin Standard Processing source and platform for each request |
| Geographical coverage | Global coverage subject to swath and observability |
| Dataset category | Common |
| Selection priority | High; source for B02 |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Provides historical thermal anomalies for regional occurrence, candidate event grouping and contextual checks. A hotspot is neither a precise ignition time/location nor a burned-area boundary; an absent row leaves observability unresolved.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 375 m nominal active-fire product |
| Native temporal resolution | Overpass acquisition; irregular for each site |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Geographic latitude/longitude |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Not verified |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | CSV, shapefile, KML and text by route |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | AOI and short date export for one VIIRS platform |
| Estimated processed size | Not verified |
| Recommended Python libraries | pandas, geopandas, shapely |

## Data structure

Confirm export headers. Typical VIIRS fields include latitude, longitude, acq_date, acq_time, confidence, satellite, scan, track, FRP and daynight. Read UTC HHMM as text and preserve platform and NRT versus Standard Processing. FRP is fire radiative power in MW and is separate from area burned.

## Dataset access

Start from FIRMS Fire Map or Archive Download and select AOI, dates and VIIRS platforms. For API access request a FIRMS MAP_KEY using the Web Services route and keep it outside the repo. The supplied direct download endpoint returned a session-expired response in web verification; use the archive navigation entry.

**Dataset terms.** NASA FIRMS attribution guidance applies. Preserve the dataset and instrument citation and check product-specific redistribution terms.

[NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/) · [NASA FIRMS direct download](https://firms.modaps.eosdis.nasa.gov/download/)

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
| Fire propagation | Partial | Detection sequences are coarse event context with irregular observation opportunities. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Withheld detections can test detection-linked outputs; they cannot validate exact arrival or burn boundaries. |

## Preprocessing strategy

Group duplicates and close detections across instruments with recorded spatial and timing tolerances, preserving raw IDs. Filter quality and non-wildfire heat sources with explicit rules. Use footprint-aware joins and require A08 observation masks or another valid coverage source before constructing likely negatives.

## Training integration

B02 can use event-linked rows [N,F] with outcome/weight and coverage columns. Compare first-detection sensitivity across confidence thresholds, platforms and buffered event groups. Hold out full fires and calendar periods.

## Advantages and limitations

Clouds, smoke, overpass gaps, small or cool fires and nonfire heat sources bias detection. Multiple platforms can observe the same fire. Coarse position and footprint limit localization.

## Final selection decision

**Common environmental input**. Scalable historical occurrence source for B02, with coverage-aware treatment of unobserved cells.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Platforms, map and available active-fire output formats | NASA FIRMS | [Source](https://firms.modaps.eosdis.nasa.gov/) | Overview and Archive Download navigation | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| Direct download returned session expired | NASA FIRMS direct download | [Source](https://firms.modaps.eosdis.nasa.gov/download/) | Session response | — | Unverified external claim or inaccessible endpoint — Unverified; verification attempt 2026-12-20 (IST) |

## Acquisition record — 2026-12-20

The three [regional CSVs](nasa_firms/samples/) total **127,075 bytes** and contain **1,618 detection rows** (191 in 2022, 518 in 2023 and 909 in 2024). The public NASA S-NPP VIIRS annual India files were verified and filtered to longitude 76.35–77.15° E and latitude 11.10–11.85° N, inclusive, without changing rows or filtering confidence. The three source files transferred 46,288,282, 45,363,702 and 43,219,694 bytes. Only the regional subsets are retained. Each file contains irregular UTC overpasses and version 2 data at nominal 375 m source support.

Headers include coordinates, acquisition time/date, confidence, version, FRP, day/night, fire type, scan/track and brightness temperatures. Use for detection-linked event grouping and regional susceptibility. These rows include different heat-source types and confidence levels. They supply neither surveyed negatives nor exact ignition labels. Credit NASA FIRMS, NASA EOSDIS and the VIIRS science product. See [NASA citation and data guidance](https://firms.modaps.eosdis.nasa.gov/download/Readme.pdf).

See the [acquisition inventory and file manifest](../ACQUIRED_DATA.md#file-manifest) for per-file sizes and SHA-256 values.
