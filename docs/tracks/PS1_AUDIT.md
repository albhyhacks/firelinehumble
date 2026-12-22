# Organiser package: requirement and capability gaps (21 Dec 2026)

No task statement came with the package: the requirements below are read from the file names and columns. Inputs were
audited without reading any value of `calibration_truth.csv` (the header only). Method: `PROTOCOL_PS1V2.md`.

| Requirement | Current capability | Defect or gap | Severity | Fix or state |
|---|---|---|---|---|
| 4096 cells, 100 m, 10-minute steps | read and checked | 4186 rows are 4096 cells plus 90 exact copies | - | handled |
| Units (feet, km/h, percent) | converted | 186 elevations in feet; half the speeds in km/h; half the thermal values in percent | - | handled, tested |
| North and wind direction | y north, direction "from" | undocumented | medium | confirmed from hot-cell drift after wind shifts; **ask** |
| Delayed and repeated packets | only arrived packets used | none found conflicting by packet id | - | tested |
| Impossible values | treated as missing | 8.5% of thermal, 16% of weather packets | medium | handled |
| Sensor reliability | quality hint weighting | no per-source reliability: no permitted labels to learn it | medium | **ask** |
| Burning, burned, unburned, unknown | estimated, provenance kept | unvalidated; burn duration guessed from readings | high | score with approval |
| False hot readings | likelihood test over 5x5 cells and 6 steps, one connected fire | about 6% of cells far from the fire read hot | high | fixed for speckle; unvalidated |
| 30-minute forecast | constant-hazard half of 60 minutes | no real data supports 30 minutes | high | stated |
| 60-minute forecast | four candidates | none validated on this world; the best runnable one failed its gate | high | score with approval |
| Uncertainty | unknown cells listed | chances are not calibrated here; no abstention rule for this data | high | open |
| Spread physics | product engine | hardly spreads (5 to 15 new cells an hour) | high | I01, I41 |
| Crews and resources | crews placed on the map | capacity and cooldown meaning unknown, unused | medium | **ask** |
| Output format | columns of `calibration_truth.csv` | assumed | high | **ask** |
| Use of `historical_transitions.csv` | not used | whether fitting on it is allowed is unknown | high | **ask** |
