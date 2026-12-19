# Requirement mapping

**Status basis.** Direct means an existing published source supplies the type of information at its own native support. Proxy means a documented transformation or indirect indicator. Preprocess means an alignment or cleaning requirement. Generate means scenario data must be produced. Implement means software behaviour must be delivered. Pending organizer means the required input awaits specifications. Unsupported identifies a specific missing evidence source.

| Authoritative project requirement | Support and dependency | Acceptance evidence |
| --- | --- | --- |
| 64 × 64 grid, 4,096 cells and 100 m spacing | Preprocess A01–A08; generate C03/E01/F01/G01 | Confirm metric affine, target shape, cell alignment and support masks |
| 6.4 km × 6.4 km, 40.96 km² domain | Preprocess; exact projected bounds from organizer AOI | Grid corner check and area calculation |
| 10-minute simulation interval | Implement and generate C03/F01/G01; preprocess weather | Verify simulated output times and transitions; cache native observations separately |
| Offline core simulation | Implement and locally cache approved inputs and models | Replay a saved scenario with network unavailable |
| Software-based implementation | Implement simulation, model, planner and UI | Reproducible local execution and technical review |
| Organizer core data required | Pending organizer A01 | Trace each mandatory organizer input to release and accepted artifact |
| Supplementary external datasets allowed | Direct/Preprocess; A02–A08 and task datasets subject to rights | Record selected sources, priority and fallback |
| Detailed organizer specs unavailable | Pending organizer | Record known unknowns and map actual schema at intake |
| Elevation | Direct A02 or A01 | Units, datum, coverage and range checks |
| Slope | Direct A01 if provided; preprocess A02 gradients | Check degrees/metre convention, derivative support and terrain agreement |
| Vegetation density | Pending organizer; proxy A03 fractions and A05 indices | Verify actual measurement or publish proxy mapping and sensitivity |
| Moisture conditions | Pending organizer; proxy A04 humidity/precipitation and A05 NDMI | Confirm live/dead/soil moisture semantics, units and estimate uncertainty |
| Wind direction | Direct A04 U/V or A01; preprocess direction | Reconstruct meteorological direction with cardinal sanity cases |
| Changing atmospheric and weather conditions | Direct hourly A04/A01; preprocess to forcing clock | Preserve native cadence and distinguish synthetic perturbations |
| Estimate wildfire ignition probabilities | B01/B02 proxies and implement; calibrated 10-minute probability unsupported | Define target and exposure, validate discrimination and calibration only with appropriate labels |
| Predict wildfire propagation patterns | Generate C03 and implement; C01/C02 pretraining at source horizons | Held-out transitions and rollouts; independent D01/D02 checks at native windows |
| Identify vulnerable regions | Generate E01 and implement using hazard, exposure and vulnerability assumptions | Verify component layers and ranking sensitivity; observed vulnerability labels unsupported |
| Estimate behaviour under changing conditions | Implement conditioned spread with C03; evaluate D01 | Weather perturbation families and historical windows |
| Physics with elevation, slope, vegetation density, moisture, wind direction and weather | Implement engine using accepted A01–A05 and parameter mapping | Controlled directional, uphill/downslope and fuel/moisture response tests |
| Dynamic wildfire progression | Implement engine and generate time sequences | State transitions, timestamp consistency and domain boundary checks |
| Multiple firefighting units and dynamic coordination | Implement and generate F01 | Replay concurrent assignments and conflict handling |
| Movement constraints | Pending A01, preprocess A02/A06, implement graph or grid feasibility | Check prohibited moves, route continuity and realistic traversal cost |
| Operational capacity and limited resources | Pending A01; generate F01/G01 and implement accounting | Validate feasible actions and resource conservation |
| Cooldown periods | Pending A01; implement action eligibility | Verify boundary step behaviour against rules |
| Prioritize high-risk regions | Implement E01-driven objective | Audit rank and protected-exposure weights |
| Optimize allocation of limited resources | Implement and evaluate G01 | Paired objective and feasibility metrics |
| Compare baseline and optimized interventions with identical initial conditions | Generate paired G01 and implement shared random controls | Replay paired runs with same initial-state and exogenous inputs |
| Handle missing values | Preprocess with validity masks and documented allowed fills | Before/after counts and coverage maps |
| Handle duplicates | Preprocess by observation/import key and cluster overlapping events | QA counts and conflict log |
| Resolve inconsistent measurements | Preprocess into common units, timestamps, rank of sources | Unit tests for ranges, conflicts and provenance |
| Process heterogeneous formats | Preprocess using parsers for actual files | Round-trip and schema checks for each source product |
| Feature engineering | Preprocess gradients, indices and causal weather | Feature dictionary, units, scale and leakage audit |
| Spatial alignment | Preprocess, clip, reproject and rasterize | CRS, extent, affine and control-feature review |
| Temporal alignment | Preprocess UTC and horizons | Observe/issue times, accumulation windows and gap masks |
| Provenance | Preprocess joined manifests and versions | Trace processed outputs to original assets and parameters |
| Reproducible preprocessing pipeline | Implement and pin dependencies | Rebuild manifests and selected artifacts from identical inputs |
| Data quality and preprocessing effectiveness | Evaluate preprocessing | Missingness, duplicates, hit rate, spatial agreement and reproducibility |
| Predictive model performance and validation | Evaluate B01/B02, C03 and independent D01/D02 | Blocked PR-AUC, IoU, area error and horizon-specific metrics |
| Simulation accuracy and consistency | Implement/evaluate; D01 independent behaviour | Replay, invariants, ROS/direction and historical comparison |
| Resource allocation efficiency | Evaluate paired G01 | Benefit per unit resource with feasibility and losses shown |
| Coordination efficiency | Evaluate F01 and G01 | Response latency, valid actions, conflicts and priority coverage |
| Total burned area | Compute from generated fire masks plus historical comparison where supported | Burned cell count × 1 ha on the target grid, with coverage noted |
| Containment time | Simulated outcome requiring agreed criterion | Report elapsed time, criterion and right-censoring |
| Resource consumption | Generated unit logs; constraints pending | Sum measured in each organizer-defined resource unit |
| Unit travel distance | Generated paths with preprocessed movement support | Metric route lengths by unit and scenario |
| Adaptability to changing conditions | Generated stress scenarios | Hold out weather/terrain families and report stratified paired sensitivity |
| Functional implementation and technical understanding | Implement all components and review methodology | Reproducible demo, assumptions and interpretability review |
| Functional simulation and decision-support platform | Implement end-to-end | Offline scenario from ingest through prediction and comparison |
| Reproducible preprocessing and predictive modelling pipeline | Implement/pin | Rebuild processed outputs and rerun split-specific training |
| Interactive simulation and resource management interface | Implement | Time controls, fire/uncertainty layers and editable permitted resource actions |
| Quantitative baseline/optimized comparison | Generate G01 and evaluate | Report paired differences and uncertainty |
| Source code and technical documentation | Implement/document | Reproducible handoff with source/data manifests and model cards |
| Methodologies, assumptions and limitations | Document | Review linked profiles and limitations before release |

### Proposed supporting variables

| Feature | Basis and dependency |
| --- | --- |
| Terrain aspect | Derive from A02 metric gradients; retain sin/cos or a flat-cell mask |
| Wind speed and wind U/V | Direct A04 components; speed from magnitude; confirm height and directional convention |
| Temperature and relative humidity | A04 or organizer weather; derive relative humidity using dew point where needed |
| Precipitation | A04 or stations; preserve accumulation period before disaggregation |
| Fuel type and fuel density | Organizer preferred; A03 land cover maps to locally calibrated fuel assumptions |
| Vegetation indices | A05 NDVI/NDMI on QA-screened reflectance |
| Roads and water bodies | A06 and A03; movement, exposure and resistance modelling |
| Settlements and infrastructure | A06 and organizer exposure layers; verify coverage and dates |

See the [registry](DATASET_REGISTRY.md) for canonical profiles and [limitations](DATASET_LIMITATIONS.md) for evidence that remains unavailable.
