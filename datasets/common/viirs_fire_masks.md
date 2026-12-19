# A08 — VIIRS/NPP Thermal Anomalies and Fire 6-Min L2 Swath 375 m VNP14IMG

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | A08 |
| Official name or proposed name | VIIRS/NPP Thermal Anomalies and Fire 6-Min L2 Swath 375 m VNP14IMG |
| Developer or publisher | NASA Land-SIPS and LAADS DAAC |
| Original publication | Not verified |
| Release date | Not verified |
| Current verified version | Collection 002 |
| Geographical coverage | Global Suomi NPP swaths |
| Dataset category | Common |
| Selection priority | Conditional; observation masks for B02 |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Supplies QA-aware fire/coverage classification for sample eligibility. Six minutes describes one orbit segment; revisit cadence depends on passes, latitude and the selected instruments.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 375 m nominal imagery-band support |
| Native temporal resolution | Overpass observations; six-minute granule segment |
| Spatial grid dimensions | Swath rows and columns; verify dimensions from NetCDF metadata |
| Physical geographical extent | Not verified |
| Coordinate reference system | Swath coordinates; full pixel latitude/longitude from matching VNP03IMG |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Effective S-NPP record start 2012-01-20 per guide |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | NetCDF4/HDF5 container (.nc) |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One VNP14IMG granule and matched VNP03IMG geolocation granule |
| Estimated processed size | Not verified |
| Recommended Python libraries | xarray, netCDF4, h5py, pyresample |

## Data structure

The NASA guide documents categorical FireMask and algorithm QA; inspect fill and missing classes, cloud, unknown, water, valid land/no-fire, and fire confidence classes against Collection 002 definitions. The guide defines cloud as class 4, land as 5, unclassified as 6 and low/nominal/high fire confidence as 7/8/9. Class 5 requires admissible QA and a valid observation to support likely-negative sampling. Match VNP03IMG by platform and acquisition start for swath-wide latitude/longitude. Fire-point coordinates alone do not geolocate the complete mask.

## Dataset access

Use the NASA LAADS collection with Earthdata Login and a scoped search by AOI and time. Fetch matching geolocation and verify acquisition identifiers and dimensions. The supplied DOI route was inaccessible in the research interface; the official LAADS listing and user guide provide the acquisition and decoding path.

**Dataset terms.** Confirm the NASA citation and collection terms for version 002; retain product DOI and original metadata.

[NASA collection user guide](https://ladsweb.modaps.eosdis.nasa.gov/archive/Document%20Archive/Science%20Data%20Product%20Documentation/VIIRS_C2_AF-375m_User_Guide_1.2.pdf) · [NASA LAADS](https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/5200/VNP14IMG/) · [Product DOI](https://doi.org/10.5067/VIIRS/VNP14IMG.002)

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
| Ignition prediction | Partial | Valid land/no-fire classifications support likely-negative sampling during observed overpasses. |
| Fire propagation | Partial | Coarse repeated masks support observed snapshots, with gaps between passes. |
| Vulnerable region identification | Partial | Fire footprints or predictions inform the hazard component. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Use at source scale only on events independent of training and tuning. |

## Preprocessing strategy

Decode mask/QA before remapping; map swath observations using documented geolocation and footprint support. Preserve overlaps and last valid observation time. Exclude invalid, cloud and missing classes from negative sampling; never map missing to zero fire.

## Training integration

Use aligned [T,H,W] categorical eligibility and validity arrays as B02 sampling inputs. Quantify valid-land coverage, sample-weight sensitivity and matching errors. Independently withhold event groups for evaluation.

## Advantages and limitations

Mixed footprints, off-nadir geometry, clouds, false negatives and different sensor times affect sampling. Valid land/no-fire means no detected fire during that observation, with detection limits.

## Final selection decision

**Common environmental input**. Improves background selection when matching granules and reliable coverage can be obtained.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| NetCDF4/HDF5 format, six-minute granules and QA | NASA collection user guide | [Source](https://ladsweb.modaps.eosdis.nasa.gov/archive/Document%20Archive/Science%20Data%20Product%20Documentation/VIIRS_C2_AF-375m_User_Guide_1.2.pdf) | Data access and product fields | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| Collection download path | NASA LAADS | [Source](https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/5200/VNP14IMG/) | Referenced in NASA guide §4.1 | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| Collection DOI route unavailable in research interface | Product DOI | [Source](https://doi.org/10.5067/VIIRS/VNP14IMG.002) | DOI resolver attempt | — | Unverified external claim or inaccessible endpoint — Unverified; verification attempt 2026-12-20 (IST) |
