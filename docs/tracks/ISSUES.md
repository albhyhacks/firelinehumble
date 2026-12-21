# Issue register

Severity: **S1** makes results or decisions wrong, **S2** biases or limits claims, **S3** minor. Opened by the audit of
21 Dec 2026. "Verified" means checked in this repository, not taken from an earlier report.

| ID | Sev | Issue | Evidence | Where | Proposed fix | Closed when | State |
|---|---|---|---|---|---|---|---|
| I01 | S1 | Spread chance is below the self-sustaining level: at cover 0.75 and no wind, 95-100% of shrub, forest, plantation and shola fires go out before 100 ha | verified, `evidence/AUD/engine_checks.txt` | `config.yaml` fuels, `engine.cross` | fit chance and speed to observed intervals | a model passes P2 GO | open |
| I02 | S2 | Grid bias: wind-driven fire head up to 17 degrees off the wind (22.5 degrees off the grid axes) | verified, same file | `engine._spread` 8 neighbours | 16 neighbours, or a level-set / minimum-travel-time front | head error under 5 degrees at all bearings | open |
| I03 | S2 | Spread speed uses the burning cell's fuel, chance the target's | read | `engine.cross` | decide from P2 fit, not by taste | measured both ways | open |
| I04 | S1 | Each fire was reduced to one window on a 6.4 km map; larger fires and later progress dropped | verified, `tools/get_real_set.py` | data builder | full progression dataset | built | **closed**, `tools/build_progressions.py` |
| I05 | S2 | A3 folds split fires only by map overlap: same-day fires with the same weather landed in different folds | verified | `tools/evaluate.py` | group by date and distance | P2 splits | fixed in P2; A3 numbers keep the caveat |
| I06 | S2 | The 2018 fires used CORINE 2018, which can show their own burn scar | read; CORINE 2018 imagery runs into 2018 | `tools/get_real_set.py` | 2012 layer up to 2018 | P2 data uses it | fixed in P2 only |
| I07 | S2 | Burned at an unknown time was treated as unburned or burned | verified: median 3%, p90 25% of burned cells | data builder | mask | P2 scoring ignores them | fixed in P2 |
| I08 | S2 | Ignition model's weather features use the detection day itself | verified, `evidence/B1/` | `tools/get_nilgiris.py` | day-before or forecast weather | rebuilt and re-scored | open |
| I09 | S2 | Ooty risk screen reuses one day's inputs; land cover 2021 applied to 2012-2020 | verified | `ai_region.predict` | daily inputs, staleness flag | stale input is refused or flagged | open |
| I10 | S2 | No forecast uncertainty or "unfamiliar conditions" refusal anywhere | read | product | interval coverage from held-out errors; input range checks | coverage measured; refusal tested | open |
| I11 | S1 | A numba compile cache can keep old engine code in the planner after an edit | verified, `evidence/C3/stale_cache.txt` | `rollout.py` | key the cache on the engine source hash | test cannot reproduce it | open |
| I12 | S2 | Saved demo cannot be reproduced; one test fails | verified, `evidence/C2/` | `runs/demo_fire.json` | owner approves a new fixture | suite passes | waiting on owner |
| I13 | S2 | No public timestamped fire perimeters for India: nothing about Indian accuracy can be validated | searched 21 Dec 2026 | data | request from FSI / state forest department | data received | **blocked**, owner |
| I14 | S3 | Weather and elevation services used are free for non-commercial use (Open-Meteo); a department deployment needs its own licence or ECMWF/IMD access | provider terms, not yet read in full | data pipeline | read terms, choose source | written decision | open |
| I15 | S3 | Fuel classes and cover fractions are assumed from 25 ha land-cover units, not measured fuel | read | `fuel_of` | compare Portuguese national fuel map | error measured | open |
