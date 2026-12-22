# Frozen-baseline reachability investigation

21 December 2026. Scope is the 48 already examined Portuguese development incidents. Git HEAD `984b1a668ae866e97b096eb73347e65487e54aac`. The script asserts M0's SHA-256 hashes for `config.yaml` and `runs/real_final_reference.json`. No model, data, configuration, test criteria or application source was modified. These incidents have been opened previously and cannot be a fresh final test.

## Independent verification and decomposition

`run.py` implements a separate heap-based earliest-arrival solver. It uses the frozen edge travel-time formula but has its own queue and cell update logic. For every incident, its full 64×64 arrival-time map matches `fireline.engine.earliest` exactly, including which cells are unreachable. Thus the prior 4,630 count is reproduced independently of the engine's queue implementation, while still sharing its physical crossing law. This is an independent implementation check, not independent physical validation.

The 4,630 are **observed new cells within modeled burnable land** that are not reached by the mapped follow-up time. A disjoint decomposition gives 319 topologically disconnected cells and 4,311 connected cells whose earliest arrival is too late. All 319 disconnected cells occur in `VilaPoucaAguiar_16092024_2`. Another 49 observed burned cells across seven incidents fall on modeled nonburnable land and are excluded by the original scorer. They are outside the 4,630 denominator. Removing them would make the size deficit larger. No observed mask touches the 64×64 edge. Every simulation duration matches its saved mapped interval, from 60 to 705 minutes.

| Frozen mechanism or isolated probe | Missed observed cells | Median reachable / observed new area | Mean newly burned IoU | Median / p95 runtime per incident |
|---|---:|---:|---:|---:|
| Independent baseline, all feasible crossings succeed | **4,630** | 0.4644 | 0.1877 | 172.8 / 181.7 ms |
| Engine `earliest`, same inputs | **4,630** | 0.4644 | 0.1877 | 3.4 / 3.7 ms |
| Flat elevation, all other inputs unchanged | 4,730 | 0.4673 | 0.1648 | 172.4 / 179.2 ms |
| Zero wind, all other inputs unchanged | 5,158 | 0.3335 | 0.1128 | 172.4 / 180.4 ms |
| First archived wind held through the event | 4,676 | 0.4911 | 0.1851 | 172.7 / 180.4 ms |
| Spatial moisture replaced by its own map mean | 4,631 | 0.4549 | 0.1865 | 173.3 / 179.7 ms |
| Same archived wind sampled at one-minute boundaries | 4,629 | 0.4644 | 0.1877 | 173.2 / 179.1 ms |

These are diagnostic all-success reachability bounds, not stochastic forecasts. The ordinary saved 200-seed model had median area ratio 0.102 and mean IoU 0.042. Difference from the all-success bound shows stochastic failed crossings matter, while the bound proves they cannot be the whole explanation. All ratios are per-incident before taking the median, and spatial IoU is per-incident before taking the mean. Per-incident hit, miss, false-positive area, area ratio, IoU and runtime are in [`per_event.csv`](per_event.csv). Topology and independent-arrival comparison are in [`decomposition.csv`](decomposition.csv). Probe directions differ by incident, so single-factor deltas must not be interpreted as fitted effects.

## Ranked causal findings

1. **Travel time under stored environmental fields is the dominant measured constraint.** Even with guaranteed crossing success, 4,311 connected observed cells miss their arrival deadline. `fireline/engine.py:32-49,53-86` defines this physical limit. The ablations show archived wind helps reach observed cells, while removing slope does not improve aggregate alignment. Replacing the spatial moisture field with its own mean changes missed cells by one, which suggests spatial moisture variation has little effect under these stored estimates. It does not test whether the moisture estimates are accurate. They do not identify a particular incorrect coefficient. Fuel-specific speed, moisture, local wind, slope, source ignition geometry and missing spotting remain competing explanations. The data do not permit a unique physical root cause.
2. **Topology and land-cover passability are a confirmed localized mismatch.** `tools/get_real_fires.py:24-40,75-77,93-103` maps CORINE classes to burnable fuel and clips the initial rasterized fire to fuel. One incident has 319 observed burnable cells disconnected from the stored start through that map. Forty-one observed cells in the same incident are classified nonburnable. Check the original polygons, spotting or fire merges, land-cover vintage and mapping before changing a barrier. No barrier was removed in this sprint.
3. **Stochastic one-attempt-per-directed-edge behavior further limits spread.** `fireline/engine.py:78-86` hashes one random draw for each directed edge. The original 0.102 median ratio lies well below the all-success 0.4644 bound. This is a mechanism-level explanation, not a quantified additive allocation of the 4,630 unreachable cells. The fixed crossing probability is per edge, not per ten-minute update, so a timestep probability conversion error is not present in this rule.
4. **Ten-minute wind sampling contributes little for these saved hourly weather inputs.** One-minute resampling changes one missed observed cell out of 5,846. `fireline/snapshot.py:124-127` samples archived wind, while `fireline/engine.py:72` selects it at source ignition. This does not test faster true wind fluctuations that the archived data lack. The engine's event queue can traverse more than one cell between ten-minute display frames, so there is no one-cell-per-step cap.
5. **Observation and input uncertainty are unresolved.** `tools/get_real_set.py:31-57` selects dated windows. `tools/get_real_fires.py:49-56,79-105` constructs an EPSG:32629 grid from polygons, uses different rasterization rules for initial and follow-up outlines, and uses retrospective ERA5 weather and moisture averaged over the window. Grid alignment and saved times are internally consistent. Source polygon quality, unknown cells, suppression, wind representativeness and ignition-time uncertainty have not been independently established. This evidence cannot quantify their contribution to the 0.102 ratio.

## Unit and rule check

Snapshot grid cells are 100 m square, or one hectare, and the domain spans 6.4 km each way (`config.yaml`, `fireline/snapshot.py:11-19`). Initial/follow-up rasters use EPSG:32629 metres (`tools/get_real_fires.py:24,49-56`). Fuel base speed is m/min, wind vector is east/north m/s, `wind_coef=0.1783` has implicit s/m, slope is elevation difference divided by horizontal distance, and diagonal travel covers 141.421 m (`fireline/engine.py:32-49`). Arrival time is distance divided by m/min and added to minutes since the mapped start. The archived weather request asks for m/s and converts meteorological “from” direction to a “toward” vector (`tools/get_real_fires.py:80-89`). These checks found no factor-of-60, diagonal-distance or wind-sign implementation error. Wind comes from a model and may poorly capture local fire weather.

The engine currently allows an edge crossing to finish after the source's configured burn duration, which `fireline/world.py` uses for state display. This is a confirmed rule inconsistency but would tend to increase reachable area. It does not explain the deficit. The use of `np.where(start,0,inf)` at `now=0` in the diagnostic ensures the initial fire is included in the bound.

## Saved demo fixture provenance

`git show c49282e -- runs/demo_fire.json fireline/demo.py` shows the fixture was first committed with the demo script on 20 December 2026 at 03:28:54 +0530. It records 43 ha burned and containment at minute 530, but has no source/config/dependency hashes or per-decision score trace. Two current replays yielded byte-identical 39 ha and minute 480. The first changed call is at minute 240 in the saved file versus minute 270 in the replay. A comparison from fixture commit to M0 shows no changes to `engine.py`, `rollout.py`, `world.py`, `units.py`, `synthetic.py` or `demo.py`. `planner.py` acquired an optional restricted-tactic mode and `server.py` gained other features. The prior diagnostic replay of the original fixture revision also produced 39 ha in this environment. **Confirmed:** the fixture is stale or was produced under an unrecorded runtime/state. **Unknown:** the exact first internal score or state difference at generation time. The fixture remains untouched. Reconstruct the original environment and log candidate scores at minute 240 before selecting a correction.

## Wind-update performance path

`profile_wind.py` wrapped the existing integration test without editing the app or assertion. A 5 ms event-loop wakeup was required to avoid this sandbox's idle TestClient stall. Fire 21 failed at **3.011 s** against the 3 s limit, while its new plan had the correct simulation time. The one measured `Session.wind` took 1,520 ms, including `Planner.decide` at 1,354 ms. State building and WebSocket publishing took about 31 and 35 ms for that update. The encompassing `Hub.change` took 2,955 ms. Approximately 1,400 ms elapsed outside `Session.wind` and publishing, adjacent to a 1,395 ms playback `Hub.change`. The endpoint serializes both operations under `Hub.lock` (`fireline/server.py:181-195,297-302`). **The remaining delay is consistent with lock contention from the concurrently running simulation tick.** The instrumentation did not separately timestamp lock acquisition, so this is a strong inference rather than a measured lock-wait span. Instrument lock wait and active tick duration directly before changing scheduling. The timing margin is small and host-dependent.

## Proposed corrections for later review

1. Reconcile the single disconnected incident against original dated vectors and land-cover classes. Preserve actual water, built-up areas and other justified barriers. Identify whether the disconnected progression is a separate ignition or spotting event.
2. Check representative timed-unreachable routes against local wind observations, fuel information, moisture and perimeter timing. Use field-supported rates and explicit uncertainty. Compare spatial and temporal fit, not final area alone.
3. Match initial and follow-up rasterization rules on a declared reliable support. Audit unknown cells and event time zones. Retire the 48 incidents from final-holdout use.
4. Reconstruct the demo fixture's generating environment and first differing planner score trace. Then decide whether the fixture or behavior requires change.
5. Measure actual wind-request lock wait and tick runtime across repeated warm runs. Reduce measured work or contention without relaxing the existing response target absent an authoritative requirement change.

**Decision:** stop before any permanent model modification. The observed size deficit has a verified topology/timing decomposition under the frozen inputs. Physical attribution beyond those mechanisms requires better observations.

## Reproduce

From the repository root, use Python 3.12 with `requirements.txt`. Scripts write only into this report folder. `run.py` takes about 45–60 seconds on the recorded host after JIT compilation.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/fireline_reach_jit PYTHONPATH=. .venv/bin/python docs/reachability_sprint/run.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/fireline_reach_jit PYTHONPATH=. .venv/bin/python docs/reachability_sprint/profile_wind.py
```

`summary.json`, `per_event.csv`, `decomposition.csv`, `run.log`, `wind_spans.json` and `wind_test.log` are the recorded outputs. Wall-clock performance can change with the machine and concurrent load.
