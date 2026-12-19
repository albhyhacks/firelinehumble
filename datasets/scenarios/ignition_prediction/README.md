# Ignition prediction

Estimate regional ignition susceptibility for identifying priority cells and initializing scenario sampling. A calibrated ignition probability needs a declared time horizon, well-defined time at risk, verified onset labels and representative prevalence. Use [B01](tamil_nadu_karnataka.md) as the first regional benchmark, then build [B02](regional_ignition_dataset.md) from [A07 FIRMS](../../common/nasa_firms.md), [A08 masks](../../common/viirs_fire_masks.md) and [A01 organizer records](../../common/organizer_datasets.md).

| Proposed scenario family | Common inputs | Task-specific support |
| --- | --- | --- |
| Human-access and settlement gradients | [A06](../../common/openstreetmap.md), [A03](../../common/esa_worldcover.md) | B01 regional covariates; B02 harmonized features |
| Dry versus moist pre-fire conditions | [A04](../../common/era5.md), [A05](../../common/sentinel2.md) | B01 VPD/NDVI and B02 causal weather joins |
| Cloud, no overpass and uncertain onset | [A07](../../common/nasa_firms.md), [A08](../../common/viirs_fire_masks.md), A01 | B02 observed versus unlabeled taxonomy |
| Topographic gradients and regional transfer | [A02](../../common/copernicus_dem.md), A03 | B01 blocked benchmark; B02 holdout landscapes |

Model input is a tabular row with pre-event weather, terrain, vegetation, fuel, access and observation/coverage metadata. Preserve source support when emitting a map and provide score uncertainty or missingness. Start with logistic regression, Random Forest and XGBoost. Reproduce B01’s background rules to understand the benchmark, then test event-grouped, coverage-qualified sampling for B02. Freeze features and labels before a later-season and blocked geography test; use buffers to limit spatial autocorrelation. Report PR-AUC, top-risk-area recall, calibration curves/Brier score if a probability estimand is supported, and event-clustered intervals. Check score sensitivity to pseudo-negatives and station/overpass coverage. Organizer historical ignition records, observation overlap and timestamp semantics are pending. Acquire A01 and B01 samples first, then an A07/A08 pilot and matching pre-event covariates.
