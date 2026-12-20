# Nilgiris data

Made once by `tools/get_nilgiris.py`, which needs the internet. Fireline never does. Links, dates and checksums are in
`manifest.json`. The region is 76.35 to 77.15 E, 11.10 to 11.85 N.

| File | What | Who to credit |
|---|---|---|
| detections.csv | Satellite fire detections, 2012 to 2025 | NASA FIRMS, VIIRS S-NPP 375 m |
| weather_daily.csv, weather_march_2024.json | Daily and hourly weather, a model and not a station | ERA5 (Copernicus, ECMWF) through Open-Meteo, CC BY 4.0 |
| elevation.tif | Heights of the surface, trees and roofs included | Produced using Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved |
| landcover.tif | Land cover of 2021 | (c) ESA WorldCover project 2021, contains modified Copernicus Sentinel data (2021), CC BY 4.0 |
| fire_stations.json, road distance in ignition.npz | Stations and roads | (c) OpenStreetMap contributors, ODbL |
| ignition.npz | Training table: first detection of each fire, and random cells and days | made from all of these |
| ignition_region.npz | Training table with fire history: fresh fires, and random cells and days that could have had one | made from all of these |

`region/` (100 m layers of the whole region) is not in git. Run the stages `land` and `roads` to make it again.

## Assumptions

- A detection is the first time a satellite saw a fire, not the spot where it began. No detection does not mean no fire.
- Detections within 1 km and 2 days are one fire. Days with 90% cloud or more are left out.
- Fuel: grassland is grass, shrubland is shrub. Forest with dry-season greenness (NDVI) under 0.45 is dry forest. All other
  forest counts as plantation, the faster class, because land cover cannot tell it from shola. Fields under 0.45 count as
  grass, greener ones (tea) as the slowest class. Towns, bare ground and water do not burn.
- A fresh fire has no other detection within 2 km in the 30 days before. `ignition_region.npz` uses only those.
- Past fires come from earlier years only, recent fires from 4 to 30 days before. Land cover is of 2021 and greenness of 2019
  to 2021 for every year, so scores of years before 2022 know the land slightly ahead of time.


## Offline 3D terrain

From the repository root, build the visual layer after importing the simulation snapshot.

```sh
.venv/bin/python -m fireline.terrain data/ooty.npz data/nilgiris/import.yaml data/nilgiris/elevation.tif data/nilgiris/landcover.tif --density data/nilgiris/layers.tif
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 .venv/bin/python -m fireline.server
```

Open http://127.0.0.1:8000 and choose **Imported map: ooty**. It opens in 3D on Fireline's side. **Compare** shows both sides.
The server reads data/ooty.terrain.json on map load. Rebuild it whenever the snapshot or sources change.
The preview uses the sources credited above. Tree positions, heights, colours, flames and lighting are illustrative.

For another map, substitute the matching snapshot, import YAML, elevation in metres and ESA WorldCover raster.
The optional density band (default 1, set with --band) must match the snapshot. Inputs must cover the
6.4 km square, use north-up EPSG:4326 or the grid's WGS84 northern UTM zone, and fit the existing
reader's five-million-pixel limit per raster. Sampled NoData is rejected. A 12 m RMSE threshold against
the snapshot's cell heights screens for gross misalignment. This threshold is a heuristic, not a survey tolerance.
The 225 × 225 mesh uses bilinear elevation samples. The 640 × 640 cover grid uses nearest neighbours.
The simulation, cell inspector and tactical overlays keep the 64 × 64 grid.
