# Acquisition and offline storage

## Order and sample size

Use the [registry](DATASET_REGISTRY.md) profiles for versions, links and terms, and the [acquisition inventory](ACQUIRED_DATA.md) for the files obtained, exact paths and checksums. Determine the official AOI and date range from organizer data and choose the smallest useful subset. The acquired Ooty/Nilgiris assets cover a proposed development pilot while organizer inputs remain pending. The table below preserves the original intake order and estimates.

| Order | Dataset and official distribution | Pilot and expected format | Authentication and size status |
| --- | --- | --- | --- |
| 1 | [A01 organizer intake](common/organizer_datasets.md) | One asset of each delivered family and schema | Organizer delivery route, formats and bytes pending |
| 2 | [A02 Copernicus DEM AWS](https://registry.opendata.aws/copernicus-dem/) and [A03 WorldCover](https://esa-worldcover.org/en/data-access) | Buffered AOI COG windows; GeoTIFF | Public routes; measure selected objects and actual ranged bytes |
| 2 | [A04 CDS ERA5](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels) or [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) | One day, small bounding box, weather variables; GRIB, NetCDF or JSON | CDS account/terms and API credential; API terms by provider; bytes depend on query |
| 2 | [A05 Copernicus Browser](https://browser.dataspace.copernicus.eu/) or [Sentinel-2 COG](https://registry.opendata.aws/sentinel-2-l2a-cogs/) | One clear scene; selected JP2 or COG bands plus QA | Public STAC metadata; account may apply to Copernicus downloads; bytes depend on bands/window |
| 2 | [A06 Geofabrik](https://download.geofabrik.de/) | Smallest regional PBF or verified AOI vector extract | Public extracts; use selected extract listing size |
| 3 | [B01 supplements](https://github.com/RelativelyBurberry/wildfire-wuipi), [A07 FIRMS](https://firms.modaps.eosdis.nasa.gov/) and [A08 LAADS](https://ladsweb.modaps.eosdis.nasa.gov/archive/allData/5200/VNP14IMG/) | One predictor/label GeoTIFF pair, a short CSV query and one fire-mask/geolocation granule pair | Public repo; FIRMS API MAP_KEY; Earthdata Login for granules; measure chosen files |
| 4 | [C03 generation](scenarios/fire_propagation/fireline_synthetic_dataset.md) | First local NPY/NPZ scenario and manifest for QA | Organizer rights; estimated bytes below |
| 4 | [C01 Google Cloud Storage instructions](https://github.com/google-research/google-research/tree/master/wildfire_conv_lstm) | One nonempty TFRecord shard | Public per authors; object size/access untested |
| 4 | [C02 Sim2Real-Fire mini link](https://github.com/TJU-IDVLab/Sim2Real-Fire) | One mini scenario in each available track or mini archive | OneDrive account/access and actual file sizes unverified |
| 5 | [D01 PT-FireSprd v2](https://zenodo.org/records/16279793) | Archive preview or one available event; ZIP listed | Open record; 251.8 MB compressed archive, extracted size unverified |
| 6 | [D02 CFSDS](https://osf.io/f48ry/), [H01 PyroStack](https://zenodo.org/records/20434804), [H02 DailyWildfireCAN](https://huggingface.co/datasets/DailyWildfireCAN/DailyWildfireCAN) | Canada 2018/2021 GeoTIFFs if available; PyroStack README or one year; DailyWildfireCAN representative folder | D02 sizes/access unverified; H01 catalog totals 31.7 GB; H02 over 600 GB full, 2.6 GB smallest packaged split |

## Intake and acceptance

1. Inventory approved upstream URLs, dated revisions, CRS, temporal ranges, size limits, dataset and derived-use terms, and credential mechanism. Store secrets in the approved local credential store. Keep signed URLs and query credential values out of manifests.
2. Start from listing metadata, documentation and selected representative files. Record request boundaries, asset identifiers, bytes and date. Preserve provider hash and algorithm where offered. Verify publisher file hash and size, then calculate a local SHA-256 for reproducibility. If the publisher provides no checksum, record local hash for subsequent integrity checks. Resume only when remote version or ETag permits continuity; distinguish content hashes from transport/version identifiers.
3. List archive members before extraction and check extracted size, filenames, path traversal risks and archive integrity. Read headers and a sample from each schema/track. Verify readability, NoData, units, CRS, geospatial transform, labels, dates, sensor flags and validated row/cell counts. Compare overlays and known coordinates against the project AOI.
4. Preserve immutable provider bytes and provenance in an external data root. Store raw, staging and processed artifacts separately within that root. Keep raw assets read-only after extraction. Version the processed data by schema, source manifests, effective AOI, time bounds, config and preprocessing revision. Cache final local arrays, metadata, models and scenario manifests as a self-contained offline run bundle.
5. Record changes: duplicate policies and conflict counts, filled/masked regions, native versus target resolutions, timestamp/forecast lag, cross-dataset incident overlap and split membership. Compare processed output with hand-inspected source examples. Fit normalization and imputation only on training groups.
6. Accept an input for training when rights are resolved, required features/targets and usable coverage are verified, leakage checks pass, and a small training or simulation replay from cached files can be reproduced. Document exclusions and domain-specific limits. Freeze independent validation incidents before any tuning.

## Spatial and temporal contract

Use the organizer-defined AOI with a metric projected CRS suitable for the site, such as the appropriate UTM zone when valid. Record WKT/EPSG, affine, metres, vertical datum and pixel center convention. Store arrays as row, column with row zero to the north. Preserve native geospatial metadata and transformations alongside NumPy arrays. Align a single snapped target transform across inputs. For categorical grids prefer nearest neighbour or area fractions/mode with a declared tie rule; for continuous surfaces use appropriate area-weighted or interpolation methods with QA masks. Covariate reprojection is a representation change. Finer grids do not improve observational detail.

Keep observation, issue/availability and validity timestamps separate and preserve source time zones in the manifest. Normalize to UTC and model elapsed minutes. Interpolate weather vector components or use piecewise constant forcing as a model assumption. For meteorological wind of speed s and direction d clockwise from north, vectors toward east/north are U = −s sin(d), V = −s cos(d), using radians for evaluation and m/s for speed. Convert precip totals to the interval only with a mass-consistent rule. Keep 15-minute, hourly, irregular and daily fire labels at their original support.

Use repository entry points documented by [the importer](../fireline/importer.py), [snapshot representation](../fireline/snapshot.py) and [experiment runner](../fireline/experiment.py) as integration references. Build adapters only after intake; current example fixtures and runtime interfaces may require distinct schemas from training tensors.

## Target-grid arithmetic and working storage

- 64 × 64 = 4,096 cells. One 100 m × 100 m cell covers 10,000 m² (1 ha). The domain covers 4,096 ha or 40.96 km².
- Float32 is 4 bytes per value. One spatial layer is 4,096 × 4 = 16,384 bytes (16 KiB).
- UInt8 is 1 byte per value. One spatial layer is 4,096 bytes (4 KiB).
- A 10-minute step gives 6 steps per hour and 144 steps per 24 hours. Including both time zero and the endpoint gives one more state than transitions.
- For C03, a six-hour example has 36 transitions and 37 states. Assume five static Float32 layers, five dynamic Float32 layers written at 36 times, 37 UInt8 state layers, 36 UInt8 transition masks and one UInt8 validity layer. Payload is (5 + 5 × 36) × 16 KiB + (37 + 36 + 1) × 4 KiB = 3,256 KiB per scenario. At 100–500 scenarios, that is about 317.97–1,589.84 MiB before headers, metadata or compression. Extra channels, temporal validity or materialized windows add storage; overlapping windows can reference the same stored arrays.
- Reserve an initial **10 GiB workspace outside Git** under a proposed budget of 4 GiB for approved pilot downloads and extraction, 4 GiB for approximately two copies of the maximum C03 payload plus metadata and split outputs, and 2 GiB for caches and model artifacts. Revise the budget using actual bytes and extracted-size listings before heavy acquisitions. Published MB/GB figures are vendor-listed decimal units; KiB/MiB/GiB estimates are binary.

| Format | Storage and use |
| --- | --- |
| CSV | Delimited text for point or event tables; repeated strings and decimal encoding add overhead; schema, CRS and NoData are sidecar concerns |
| GeoTIFF | Raster metadata embedded; tiled/compressed variants reduce bytes; individual TIFFs are suitable for aligned GIS outputs |
| Cloud Optimized GeoTIFF | GeoTIFF arranged for range reads and often overviews; cached windows reduce transfer, and overviews can add to total file size |
| NetCDF | Self-describing named N-D variables, coordinates and CF metadata; NetCDF4 may chunk and compress |
| GRIB | Packed meteorological messages with product and accumulation metadata; decode with compatible ecCodes definitions |
| TFRecord | Sharded streaming examples; dtype, shapes and georeferencing depend on serialization schema |
| HDF5 | Chunked, compressed and grouped arrays with attributes; tune chunking for access, validate schema outside format |
| NPZ | ZIP container for NumPy arrays; compression depends on write method, and compressed members generally require decompression for access |
| NPY | Single array with dtype and shape; fixed payload near the raw formula, supports memory mapping and needs spatial metadata sidecar |
| Shapefile | Multi-file vector package with DBF schema limitations; keep all companion files and projected CRS together |
| GeoJSON | Human-readable vector features with verbose geometry and attributes; larger transfer unless compressed |
| JSON | Useful for small manifests, scenario metadata and API responses; verbose for dense numerical grids |

Use Float32 and UInt8 NumPy arrays where precision and class ranges permit; retain CRS, affine, channel units, source support, valid masks, training split and dataset lineage within the bundle manifest.
