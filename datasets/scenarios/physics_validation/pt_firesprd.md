# D01 — The Portuguese Large Wildfire Spread Database (PT-FireSprd v2.0)

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | D01 |
| Official name or proposed name | The Portuguese Large Wildfire Spread Database (PT-FireSprd v2.0) |
| Developer or publisher | Benali et al.; University of Lisbon and collaborators |
| Original publication | [Original ESSD data paper (2023)](https://essd.copernicus.org/articles/15/3791/2023/) |
| Release date | 2025-08-22 for v2 |
| Current verified version | v2 / v2.0 |
| Geographical coverage | Portugal |
| Dataset category | Physics and historical validation |
| Selection priority | Primary physics and historical validation candidate |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Validate rate of spread (ROS), direction, fire growth rate and burned area against independent reconstructions. L1 is progression, L2 contains descriptors and L3 summarizes relatively homogeneous fire runs. V2 gives 155 Portuguese fires; the 2023 paper describes the original smaller release.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Event progression geometries; effective support varies by evidence |
| Native temporal resolution | Irregular event-specific observation and reconstruction intervals |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | 155 large wildfires in v2 |
| Historical coverage | 2015–2024 in v2 |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | v2 bundle is ZIP; Shapefile is documented for the original paper’s release, v2 member formats need inspection |
| Compression formats | ZIP distribution |
| Individual file size range | Not verified |
| Typical individual file size | 251.8 MB for the single published ZIP |
| Complete dataset size | 251.8 MB compressed v2 archive per Zenodo |
| Smallest practical downloadable subset | Archive preview or selected event from ZIP if available |
| Estimated processed size | Not verified |
| Recommended Python libraries | geopandas, shapely, pyproj, rasterio, pandas |

## Data structure

Listing gives ZENODO_PT-FireSprd_v2.0.zip. Reconstructions combine satellite, airborne, field and official reports. Direction, growth and intensity are derived; v2 intensity uses a fuel-load assumption. Use README and schema to confirm geometry types, actual files, field names, ROS units, FGR units, level relationships, timestamps and flags.

## Dataset access

Use Zenodo file preview/manifest and version DOI 10.5281/zenodo.16279793. Verify archive or selected-event access before inspecting member names and checksums. Use ESSD maps for preview. Open listing verified; archive payload was not acquired.

**Dataset terms.** V2 reusable terms Not verified in the inspected record. Confirm from publisher metadata or archive notice and cite v2 creators and DOI before redistribution. The older publication’s licence does not establish all v2 file rights.

[Zenodo v2](https://zenodo.org/records/16279793) · [Zenodo files](https://zenodo.org/records/16279793) · [ESSD original publication](https://essd.copernicus.org/articles/15/3791/2023/)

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
| Ignition prediction | Unsupported | Reconstructed progression is selected for behaviour rather than ignition susceptibility. |
| Fire propagation | Partial | Compare against reconstructed intervals and scale. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Supported | Independently reconstructed historical events can evaluate held-out progression and descriptors. |

## Preprocessing strategy

Preserve reconstruction time ranges and source confidence. Repair geometries conservatively, project metrically, and intersect sampled perimeters with the model AOI. Compare aggregate simulation growth over actual observation windows; use bearing conventions and match units. Keep full held-out fires independent of calibration.

## Training integration

Use primarily for physics checks and external transfer evaluation. Compare window area error, ROS absolute error, circular direction error and perimeter agreement with event-level uncertainty. Distinguish observed, reconstructed and simulator-derived values.

## Advantages and limitations

Irregular sampling, partial snapshots, missing support and indirect descriptors affect timing and direction. Portuguese environments shift from the organizer AOI. V2 archive member schema and licence remain intake checks.

## Final selection decision

**Independent validation candidate**. Multi-source reconstructed progression and explicit fire behaviour descriptors provide useful independent physical checks at historical observation support.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| V2 count, dates, levels, reconstruction and DOI | Zenodo v2 | [Source](https://zenodo.org/records/16279793) | Description and Details | 2026-12-20 (IST) | Product metadata inspection — Verified from published metadata |
| V2 ZIP and compressed size | Zenodo files | [Source](https://zenodo.org/records/16279793) | Files | 2026-12-20 (IST) | Dataset manifest or archive listing — Verified from provider listing |
| Original release methods and validation context | ESSD original publication | [Source](https://essd.copernicus.org/articles/15/3791/2023/) | Methods, datasheet and data availability | 2026-12-20 (IST) | Official publication — Verified from publication |
