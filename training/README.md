# Regional training experiment

This experiment uses the public B01 Tamil Nadu–Karnataka GeoTIFFs from [the author repository](https://github.com/RelativelyBurberry/wildfire-wuipi/tree/12b8f422bf89953e354992e7b8e29b11bfcf8366). Download those files into a local directory. The [input manifest](regional.json) records each source raster checksum, shape, transform and alignment method. Rasterio is an optional training dependency.

Run `python -m fireline.regional SOURCE_DIR OUTPUT_DIR` to reproduce the first regional benchmark, then `python -m fireline.regional_next SOURCE_DIR OUTPUT_DIR/next-run` to reproduce the logistic selection. The second command reads `OUTPUT_DIR/regional.json`. The tracked [results](next-run/results.json) and [saved model](next-run/regional_logistic.joblib) are from that run.

The split is by geographic columns with buffers. Validation selected regularization. The eastern test block remained held out. The target is a 2023 MODIS detection pixel, with background pixels that have not been confirmed fire-free. This is a susceptibility benchmark. It does not validate daily ignition probabilities, ten-minute spread, or operational deployment. The app model remains unchanged.
