# Dataset limitations

| Limitation | Effect and handling |
| --- | --- |
| No independent 100 m, 10-minute wildfire truth verified | The FIRELINE grid and clock define the simulation. Report target-rate synthetic performance and compare history at its observed/reconstructed support. |
| Temporal mismatch | Google’s 15-minute, Sim2Real-Fire’s nominal hourly, PT-FireSprd’s irregular and Canadian daily data answer different questions. Preserve original labels and use distinct evaluation horizons. Interpolation creates derived states. |
| Spatial mismatch | Work in a projected grid and preserve footprint context. Upsampling a detection or weather value leaves native support unchanged. A Google 126 × 126 patch spans 3.78 km at 30 m, smaller than the 6.4 km domain. |
| Synthetic-to-real gap | C01, C03 and generated agent/strategy outcomes depend on modelling rules. A simulator cannot independently validate itself with those labels. Use independent events and sensitivity experiments. |
| Regional shift | US, Canada and Portugal differ from the organizer region in fuels, weather, topography, season and observation protocols. Verify transfer and calibration against local information. |
| Limited fuel moisture and vegetation truth | NDVI/NDMI, reanalysis humidity and land-cover classes describe proxies. Live/dead fuel moisture or mass needs calibration or direct measurement. |
| Missing operational histories | Agent actions, consumption and containment are simulated; organizer capacity, cooldown and movement limits are pending. |
| Ignition label uncertainty | Thermal anomalies are detections. Earliest observed hotspots can lag onset, have spatial uncertainty or reflect other heat sources. A missing detection leaves unobserved and no-detected-fire cases distinct. |
| Weather limits | Hourly, 0.25° ERA5 supplies coarse reanalysis, with local effects and gusts unresolved. Station observations are point checks with separate uncertainty. ERA5 and ERA5-Land are distinct products. |
| Burned-area and arrival uncertainty | Final perimeters cannot timestamp arrival. Historical perimeters are incomplete snapshots; D02 arrival dates are reconstructed with interpolated hotspots. Compare with time windows and visibility, not exact subdaily timing. |
| Licensing | Data rights must be confirmed independently of code licences. Preserve attribution and licence notices, check mixed-layer terms and review derived redistribution before export. |
| Leakage | Split by complete historical fire or generated scenario, grouping sibling map/weather variants and overlapping patches. Do this before transforms and fit imputation/scaling on training folds only. Keep post-event satellite data and future actual weather out of causal feature sets. |
| Canadian overlap | H02 explicitly includes CFSDS (D02) yearly tables. An overlap audit must compare Canadian event IDs, date windows, footprints and source lineage, particularly for 2017–2021. |
| Organizer pending | Domain bounds, native resolution, files, historical records and operational values await delivery. Prioritize organizer inputs; mark proposed fallback mappings and missing capabilities in the intake report. |
| Vulnerability ground truth | E01 is explainable aggregation with uncertain exposure and fragility. No independent damage labels are assumed. |
| Access and reproducibility | Some catalog routes require sessions or accounts. Keep exact working request recipes, cached permitted subsets and versions so the core simulation works offline. |
