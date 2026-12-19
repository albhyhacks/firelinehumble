# Common environmental and observation inputs

Use [A01 — organizer data](organizer_datasets.md) as the source of record. The supplementary layers below are referenced directly by scenarios so that licence, spatial support and quality decisions stay with the underlying source. For conversions and ingest checks, use the [acquisition guide](../DATA_ACQUISITION.md).

| ID | Dataset | Typical project input |
| --- | --- | --- |
| A01 | [Organizer core datasets](organizer_datasets.md) | Authoritative environment, historical records and operational constraints, pending delivery |
| A02 | [Copernicus DEM](copernicus_dem.md) | Surface elevation; metric slope and aspect |
| A03 | [ESA WorldCover](esa_worldcover.md) | Land-cover fractions, potential fuel classes and context |
| A04 | [ERA5](era5.md) | Hourly regional weather forcing and pre-event covariates |
| A05 | [Sentinel-2 L2A](sentinel2.md) | Pre-fire vegetation indices, moisture proxies and observation age |
| A06 | [OpenStreetMap](openstreetmap.md) | Roads, settlements, infrastructure and water geometry |
| A07 | [NASA FIRMS](nasa_firms.md) | Thermal detections and candidate historical events |
| A08 | [VNP14IMG](viirs_fire_masks.md) | Valid observation/no-detection masks and fire confidence |

Use source tags organizer, observed, modelled and synthetic in the processed manifest. Satellite detection-derived labels carry observation and processing provenance. Keep raw resolution, source footprint and timestamps with every resampled input.
