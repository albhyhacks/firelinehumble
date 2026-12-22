# Files of the experimental research mode

- `v0.pkl`, `v0.sha256`: the V0 forecaster evaluated in `docs/tracks/evidence/P6/`. Loaded only if the checksum matches.
- `fires/`: three development fires for replay, chosen by the rank rule of `tools/demo_forecast.py` (weak, median and
  strong growth case). **The saved model was fitted on these fires too: replaying them shows behaviour, not accuracy.**

Sources: burned-area maps PT-FireSprd v2.0, Benali et al., doi 10.5281/zenodo.16279793, CC BY 4.0. Heights: produced using
Copernicus WorldDEM-30 (c) DLR e.V. 2010-2014 and (c) Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by
the European Union and ESA; all rights reserved. Land cover: CORINE, European Environment Agency, Copernicus Land Monitoring
Service. Weather: ERA5 (Copernicus, ECMWF) through Open-Meteo, CC BY 4.0.
