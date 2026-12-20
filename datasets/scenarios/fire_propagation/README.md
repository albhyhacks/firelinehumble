# Fire propagation

Estimate newly burned cells and next fire state to anticipate evolving threats and compare interventions. [C03 FIRELINE scenarios](fireline_synthetic_dataset.md) are the proposed target-domain train/fine-tune dataset. [C01 Google Wildfire ConvLSTM](google_wildfire_convlstm.md) and [C02 Sim2Real-Fire mini](sim2real_fire.md) provide optional 15-minute and hourly transfer experiments. [A01 organizer data](../../common/organizer_datasets.md) governs target-domain generation.

| Proposed scenario family | Common inputs | Task-specific support |
| --- | --- | --- |
| Flat versus steep terrain | [A02 DEM](../../common/copernicus_dem.md), A01 | Generate with C03; C01 provides slope context; [D01](../physics_validation/pt_firesprd.md) for historical checks |
| Dense versus sparse vegetation | [A03 WorldCover](../../common/esa_worldcover.md), [A05 Sentinel-2](../../common/sentinel2.md), A01 | C03 parameterized fuels; C02 environmental representation |
| High versus low moisture | A01, [A04 ERA5](../../common/era5.md), A05 | C03 conditional forcing, C01 simulated fuel moisture |
| High versus low wind, or changing wind direction | A01, A04 | C03 variable series; C01 static within case, C02 separate hourly transfer |
| Single ignition versus multiple ignition locations | A01, [A07 FIRMS](../../common/nasa_firms.md) event context | C03 generated initial states |
| Changing heat, humidity and precipitation | A01, A04 | C03 scripted or cached weather, C02 hourly covariates |

Start with an organizer-aligned terrain and fuel bundle, causal forcing and valid-cell masks. Generate complete event sequences with recorded initial states, parameters and seeds. Fit persistence and spatial baselines before testing a compact U-Net or ConvLSTM on [B,T,64,64,C]. Score one-step newly burned probability, next state and autoregressive sequences with masked PR-AUC/IoU, area bias, front displacement and long-horizon drift. Test held-out complete scenarios grouped by domain, seed families and weather forcing; use D01 irregular observation windows for independent checks. Train separate heads at different prediction horizons and patch-pretrain C01 with fixed physical footprint. Weather resolution, fuel priors and observations limit realism. Acquire A01 and geospatial pilot first, begin C03 generation after simulator QA, then try C01 one shard and C02 mini. Keep validation incidents out of adaptation and confirm units and licence before comparing models.
