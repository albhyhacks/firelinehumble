# Current dataset selection

Every dataset remains pending acceptance into the FIRELINE pipeline. Primary indicates the current engineering shortlist for a specific role. A01 is mandatory under the project specification. Acceptance requires delivery or successful generation, licence review, data/QA inspection and a passed pilot. Method-specific evaluation follows afterwards.

| Priority | Dataset | Intended role | Acceptance gate |
| --- | --- | --- | --- |
| Mandatory | [A01 Organizer core](common/organizer_datasets.md) | Environment and operations source of record | Obtain actual specification, rights and representative files |
| Primary target build | [C03 FIRELINE synthetic](scenarios/fire_propagation/fireline_synthetic_dataset.md) | Target-resolution train and fine-tune data | Verify simulator, environment, rollout QA and scenario-disjoint splits |
| Primary external pretraining | [C01 Google Wildfire ConvLSTM](scenarios/fire_propagation/google_wildfire_convlstm.md) | 15-minute simulated patch pretraining | Verify a TFRecord shard, rights and alignment; 10-minute transfer requires C03 |
| Complementary pretraining | [C02 Sim2Real-Fire mini](scenarios/fire_propagation/sim2real_fire.md) | Hourly multimodal transfer and method pilot | Verify mini access, members and historic/simulated label lineages |
| Primary regional ignition benchmark | [B01 Tamil Nadu–Karnataka](scenarios/ignition_prediction/tamil_nadu_karnataka.md) | Spatially blocked susceptibility benchmark | Inspect raster set and rights; reproduce background labels and test blocks |
| Primary regional build | [B02 FIRMS-based integration](scenarios/ignition_prediction/regional_ignition_dataset.md) | Coverage-aware regional label and predictor assembly from A07 and A08 | Build and freeze events, background taxonomy and prospective holdouts |
| Primary independent physics candidate | [D01 PT-FireSprd v2](scenarios/physics_validation/pt_firesprd.md) | Historical behaviour and perimeter comparison | Verify v2 archive schema, rights and comparable observation windows |

The common inputs are [A02 DEM](common/copernicus_dem.md), [A03 WorldCover](common/esa_worldcover.md), [A04 ERA5](common/era5.md), [A05 Sentinel-2](common/sentinel2.md), [A06 OSM](common/openstreetmap.md), [A07 FIRMS](common/nasa_firms.md) and [A08 VIIRS fire masks](common/viirs_fire_masks.md) when obtainable. Prefer organizer layers where suitable, document the fallback and retain original support. Use [E01](scenarios/vulnerability_prediction/vulnerability_layer.md), [F01](scenarios/multi_agent_coordination/generated_agent_scenarios.md) and [G01](scenarios/resource_optimization/intervention_scenarios.md) as proposed products for risk aggregation and intervention evaluation.

Conditional additions are [D02 CFSDS](scenarios/physics_validation/canadian_fire_spread.md) for daily historical checks, [H01 PyroStack](alternatives/pyrostack.md) for a longer-horizon US benchmark, and [H02 DailyWildfireCAN](alternatives/dailywildfirecan.md) for daily Canadian spread. CFSDS and DailyWildfireCAN require an explicit overlap audit because the latter includes CFSDS source tables. The [reserve catalog](alternatives/README.md) includes ten further fallbacks or benchmark options.
