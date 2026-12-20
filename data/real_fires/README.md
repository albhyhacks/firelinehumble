# Real fires

The two files here are Monchique 2018 and Vila Real 2022, made by `tools/get_real_fires.py`. `tune/` has 57 fires of 2015 to 2021 and
`test/` 48 of 2022 to 2024, made by `tools/get_real_set.py`. **Do not score or look at `test/` before the final test.** Both tools need the internet. Sources are listed in the `_sources.json` files.

- Burned area maps: PT-FireSprd v2.0, Benali et al., doi 10.5281/zenodo.16279793, CC BY 4.0. Times are taken as local time.
- Heights: produced using Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided
  under COPERNICUS by the European Union and ESA; all rights reserved.
- Land cover: CORINE Land Cover 2018, and 2012 for fires before 2018, European Environment Agency, Copernicus Land Monitoring Service. Our fuel classes are assumed from it.
- Weather: ERA5 (Copernicus, ECMWF) through Open-Meteo, CC BY 4.0. A 25 km model, weak in mountain wind.
