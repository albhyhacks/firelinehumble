# B02 — FIRELINE integrated regional ignition dataset

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | B02 |
| Official name or proposed name | FIRELINE integrated regional ignition dataset |
| Developer or publisher | FIRELINE project |
| Original publication | Not verified |
| Release date | Proposed |
| Current verified version | Not constructed |
| Geographical coverage | Organizer AOI plus regional training blocks |
| Dataset category | Ignition prediction |
| Selection priority | Primary regional build after data intake |
| Verification status | Project design only; no dataset files available for inspection. |

## Purpose

Integrate A07 detections, A08 valid-coverage masks, A02–A06 predictors and A01 historical records when available. Start with regional susceptibility and upgrade to probability only with defensible onset time, at-risk windows and sampling design.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | Proposed mixed native support with explicit analysis grid |
| Native temporal resolution | Proposed event or overpass windows; define estimand before sampling |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Not verified |
| Coordinate reference system | Not verified |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | Not verified |
| Number of channels | Not verified |
| Data types | Not verified |
| File formats | Proposed Parquet plus GeoTIFF or NPZ and metadata |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | Proposed region/time pilot |
| Estimated processed size | Not verified |
| Recommended Python libraries | pandas, geopandas, rasterio, xarray, scikit-learn |

## Data structure

Proposed row keys are event_group, analysis_cell, UTC window and source observation ID. Store label class (detected event, valid-observed likely negative, unlabeled), observation confidence, exposure interval, footprint support, weights and feature cutoff. Keep feature, label and QA manifests separately; the label ontology and analysis scale are proposed.

## Dataset access

Build locally from the linked scenario README and accepted upstream source snapshots. Publish a dataset card and internal version after checks; there is no current archive, preview or service endpoint.

**Dataset terms.** Not verified for a combined release. Carry upstream terms, OSM obligations and organizer restrictions into a derivative-use review.

External repository, download, DOI and preview have no verified listing for this project dataset.

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Spatial joins produce target-grid context while preserving point or footprint support. |
| 100 m spacing | Unsupported | Point or footprint support does not establish 100 m observational coverage. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Unsupported | Provides no usable elevation layer. |
| Slope | Unsupported | Provides no usable slope layer. |
| Vegetation density | Partial | WorldCover fractions and pre-fire Sentinel-2 indices act as proxies. |
| Moisture | Partial | Humidity, precipitation, NDMI and supplied moisture fields have distinct meanings. |
| Wind | Partial | A04 or organizer inputs provide U and V at their native support. |
| Changing weather | Partial | Time-aligned weather features are derived from local cached forcing. |
| Ignition prediction | Partial | Supports detection-linked occurrence or narrowly defined ignition labels if organizer records permit. |
| Fire propagation | Partial | Environmental forcing or static covariate; requires separate fire states. |
| Vulnerable region identification | Partial | Context for hazard or exposure aggregation; requires other layers. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Partial | Hold out events and periods; independent truth requires separate suitable outcomes. |

## Preprocessing strategy

Cluster space/time detections into events using independently justified tolerances. Flag earliest reliable observations as approximate onset candidates; remove industrial heat and prescribed burns only with documented evidence. Sample observed valid land with no detections, matched on platform/date/biome, buffered from positives and weighted for sampling. Keep cloud, absent swath coverage and unknown observations unlabeled. Join using footprint geometry, latest eligible pre-observation composites and timestamped weather. Hold out entire fire groups, buffered spatial blocks and later seasons; group overlapping windows and fit scalers only on training.

## Training integration

Fit logistic, Random Forest and gradient-boosted baselines on [N,F]; produce [N,1] susceptibility scores. Report held-out event PR-AUC, top-area recall, reliability for defined outcomes, coverage and sensitivity to label thresholds/class weights. Avoid calibrated ten-minute probability claims absent outcome and exposure evidence.

## Advantages and limitations

Sensor performance, censoring, spatial dependence and operational decision confounders affect labels. Resampling preserves original observational support. Upstream availability and permissions block construction.

## Final selection decision

**Proposed generated dataset**. Supplies the best controlled path to regional labels and provenance under organizer precedence. The integrated dataset has yet to be constructed or validated.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Requirements, scope and current dependency | FIRELINE requirement mapping | [Project requirements](../../REQUIREMENT_MAPPING.md) | Project contract and organizer intake | — | Proposed design; generation and validation pending |
