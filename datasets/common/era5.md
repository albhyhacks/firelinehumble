# A04 — ERA5 hourly data on single levels

## Dataset identity

| Field | Value |
| --- | --- |
| Dataset ID | A04 |
| Official name or proposed name | ERA5 hourly data on single levels |
| Developer or publisher | ECMWF and Copernicus Climate Change Service |
| Original publication | Not verified |
| Release date | 2018-06-14 initial CDS publication; rolling |
| Current verified version | ERA5 single levels; pin final ERA5 versus ERA5T |
| Geographical coverage | Global |
| Dataset category | Common |
| Selection priority | High; changing weather inputs |
| Verification status | Public documentation reviewed; selected files and experimental performance unverified. |

## Purpose

Supplies scenario forcing and pre-event covariates for ignition and spread. Reanalysis merges model dynamics and observations and has different support from station readings.

## Technical specifications

| Specification | Value |
| --- | --- |
| Native spatial resolution | 0.25° regular atmospheric CDS grid |
| Native temporal resolution | Hourly |
| Spatial grid dimensions | Not verified |
| Physical geographical extent | Global |
| Coordinate reference system | Geographic latitude/longitude; record longitude convention |
| Number of samples | Not verified |
| Number of scenarios or historical events | Not verified |
| Historical coverage | 1940 to present per catalog |
| Number of channels | Variable selection; proposed t2m, d2m, u10, v10 and tp |
| Data types | Continuous fields |
| File formats | GRIB; NetCDF; derived JSON via Open-Meteo |
| Compression formats | Not verified |
| Individual file size range | Not verified |
| Typical individual file size | Not verified |
| Complete dataset size | Not verified |
| Smallest practical downloadable subset | One AOI request for one day and required variables |
| Estimated processed size | Not verified |
| Recommended Python libraries | cdsapi, xarray, cfgrib, eccodes, netCDF4 |

## Data structure

Select 2 m temperature and dew point in K, 10 m wind components in m/s and total precipitation in metres of water equivalent. Record accumulation definition for the chosen endpoint, calendar, variable attributes and provisional status. Derive relative humidity from temperature/dew point using a pinned saturation-vapour-pressure equation.

## Dataset access

Use the Climate Data Store download tab or its generated CDS API request. Register and accept applicable terms, obtain a personal credential outside the repo, and test a tiny UTC bounding box/date request. The Open-Meteo historical interface serves a separate JSON delivery; explicitly select ERA5, archive request parameters and check service terms and any provider downscaling.

**Dataset terms.** CDS lists a CC-BY licence. Follow the CDS citation and attribution for DOI 10.24381/cds.adbb2d47 and archive the applicable text. Open-Meteo has separate service terms.

[Climate Data Store](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels) · [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api)

## Requirement compatibility

Ratings refer to the documented dataset or proposed design. Each rating describes the capability and its boundary.

| Requirement | Status | Explanation |
| --- | --- | --- |
| 64 × 64 grid | Partial | Requires clipping a georeferenced extent and recording padding or coverage. |
| 100 m spacing | Partial | Can be represented on the target grid with source support and uncertainty preserved. |
| 10-minute cadence | Unsupported | Provides no independently sampled 10-minute transitions for the target domain. |
| Elevation | Unsupported | Provides no usable elevation layer. |
| Slope | Unsupported | Provides no usable slope layer. |
| Vegetation density | Unsupported | Provides no vegetation-density information. |
| Moisture | Partial | Dew point and temperature support humidity estimation; precipitation can drive a moisture model. |
| Wind | Supported | Supplies near-surface horizontal wind components at native support. |
| Changing weather | Supported | Provides hourly changing meteorological forcing at native support. |
| Ignition prediction | Partial | Covariate for regional susceptibility; requires separate outcome labels. |
| Fire propagation | Partial | Environmental forcing or static covariate; requires separate fire states. |
| Vulnerable region identification | Partial | Context for hazard or exposure aggregation; requires other layers. |
| Multi-agent coordination | Unsupported | Contains no coordination states or actions. |
| Resource optimization | Unsupported | Contains no paired intervention outcomes. |
| Offline operation | Partial | Local use depends on acquiring and verifying the selected subset. |
| Independent model validation | Unsupported | Supplies no independent wildfire outcome labels. |

## Preprocessing strategy

Retain native values and source coordinates. Convert K to °C and precipitation m to mm; allocate accumulations with a documented conservation rule. For forcing, interpolate U/V or hold hourly values and flag the assumption. Preserve weather issue and valid times for causal evaluation.

## Training integration

Weather vectors [T,C] may be broadcast to [T,64,64,C] inside the simulation. Feed only allowable weather at issue time for forecasts. Benchmark held versus interpolated forcing and compare available station evidence.

## Advantages and limitations

Coarse grid can miss terrain-driven wind, humidity extremes and convective rain. Hourly reanalysis is modelled forcing. Finer sampling or interpolation adds no independent observations. ERA5-Land is a separate product with different resolution and selection.

## Final selection decision

**Common environmental input**. An auditable historical forcing source with controlled sampling. Local weather and organizer inputs take precedence where available.

## Evidence and verification

| Claim | Supporting source | Exact URL via link | Section or record | Date accessed | Verification status |
| --- | --- | --- | --- | --- | --- |
| Product, spatial grid, timing and variables | Climate Data Store | [Source](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels) | Overview, variables and Download | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |
| ERA5 versus ERA5-Land and JSON interface | Open-Meteo | [Source](https://open-meteo.com/en/docs/historical-weather-api) | Data sources and API response | 2026-12-20 (IST) | Official catalog or dataset documentation — Verified from provider documentation |

## Acquisition record — 2026-12-20

[ooty-era5-hourly-2024-03.json](era5/samples/ooty-era5-hourly-2024-03.json), **34,436 bytes**, is the untouched [Open-Meteo ERA5 response](https://archive-api.open-meteo.com/v1/archive?latitude=11.41&longitude=76.70&start_date=2024-03-01&end_date=2024-03-31&hourly=temperature_2m,relative_humidity_2m,dew_point_2m,wind_speed_10m,wind_direction_10m,precipitation&models=era5&wind_speed_unit=ms&temperature_unit=celsius&timezone=GMT&elevation=nan&cell_selection=nearest). Verified 744 consecutive UTC hours with finite temperature, relative humidity, dew point, 10 m wind speed/direction and precipitation. Requested 11.41° N, 76.70° E; source grid point 11.5° N, 76.75° E at 0.25° ERA5 support. Use it for offline replay forcing. There is no independently observed 100 m or 10-minute weather series in the file. [Open-Meteo terms](https://open-meteo.com/en/terms) identify CC BY 4.0 for data and non-commercial free API access. Credit Open-Meteo and Copernicus Climate Change Service/ECMWF ERA5.

See the [acquisition inventory and file manifest](../ACQUIRED_DATA.md#file-manifest) for per-file sizes and SHA-256 values.
