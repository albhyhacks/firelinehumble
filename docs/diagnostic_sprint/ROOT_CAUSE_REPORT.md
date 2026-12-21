# Controlled diagnostic sprint, 20 December 2026

**Scope.** Read-only diagnosis against the frozen M0 baseline at Git `984b1a668ae866e97b096eb73347e65487e54aac`. The SHA-256 of `config.yaml` is `34960a1d4c4c54a4a91b7e71317b7997bae749304a71d75d87d1815b640807ea`. The reference historical result is `bfa5098c0a3c34104f66db7ffa3334c138ed02ce13bd81d799826bf1b2317dcc`. These match `../intelligence_m0/baseline_manifest.json`. No model, configuration, scoring code or test assertion was edited. The original 48-event final set was already opened before this sprint. All analysis here is diagnostic and cannot serve as a new final evaluation.

## Answer to the 0.102 area-ratio question

The ratio is the **median across 48 incidents of median simulated additional burned cells divided by observed additional burned cells**, excluding the initial fire and nonburnable model cells. It is a size ratio, not an accuracy percentage. Each incident has 200 simulation seeds, so there are 48 independent mapped incidents, not 9,600 independent observations. Source is `tools/score_real_fires.py:22-52`; saved per-event numbers are in `runs/real_final_reference.json`.

**Confirmed immediate cause under the stored inputs.** The travel times and passable-cell map in the unchanged propagation engine are insufficient to reach much of the observed fire by the recorded follow-up time. For each incident I forced every otherwise permissible crossing to succeed using the engine's `earliest` routine, with no firebreaks. On this optimistic bound, 4,630 of 5,846 observed new burnable cells were still unreachable by their mapped times. At least one observed cell was unreachable in 47 of 48 incidents. The median all-success reachable area was 0.464 times observed new area; it was below the observed area in 36 incidents. This isolates the shortfall beyond random failed crossings. It does **not** identify one responsible physical input or prove that a particular speed coefficient is wrong. The observed incidents may include spotting and uncertain perimeter times, while stored fuel and weather are approximations.

| Check | Evidence | Conclusion |
|---|---|
| Same simulated and observed duration | Every saved `minutes` matched `_mapped.npz` minute, 60–705 min | Full-duration versus truncated-duration comparison is ruled out for these files. |
| Initial masks | All 48 stored ignition masks were contained in the corresponding observed burned mask | No missing initial pixels in these rasterized comparisons. Source outlines still need external validation. |
| Domain clipping | No observed or initial mask touched a 64×64 boundary | Direct edge clipping does not explain these 48 area ratios. The dataset builder also rejects windows wider than 5.4 km. |
| Burnability mismatch | 49 observed burned pixels fall on modeled nonburnable cells across seven incidents, including 41 in one incident | Confirmed land-cover/label mismatch. The scorer excludes these from its denominator, which would tend to raise the reported ratio, so it cannot explain the low ratio. |
| Probability versus travel time | All-success bound remains far too small | Random spread failures make the ordinary predictions smaller, but are not the sole cause. |
| Moisture cutoff | No scored observed new cell had stored moisture at or above the 0.30 extinction threshold | The hard moisture stop does not directly exclude observed target cells. Moisture still slows crossings and can block routes through other cells. |

The original scorer's mean AP is 0.211, mean IoU 0.042 and median size ratio 0.102. `event_audit.csv` and `physical_bounds.csv` give all 48 incidents and make the conclusion inspectable.

## Observation matching and limits

`tools/get_real_set.py:31-57` selects the first dated spread window, requires a mapped start and an interval of 1–14 hours, and rejects a window whose geometry exceeds the map margin. `tools/get_real_fires.py:49-56` centers a 100 m EPSG:32629 grid on the source polygons. At `:93-105`, the initial polygon is rasterized with `all_touched=True` and intersected with modeled burnable fuel. The follow-up polygon uses the default center-based rasterization and is unioned with the initial mask. This creates a **confirmed difference in rasterization rules**. Its quantitative effect on the 0.102 ratio has not been measured against the original vectors, and the stored initial-mask inclusion test cannot reveal it. Propose a controlled rerasterization comparison before calling it a cause.

The snapshots use real Portuguese progression outlines, modeled ERA5 weather, CORINE-derived fuel and assumed density/moisture. `tools/get_real_fires.py:79-95` downloads archived weather for the whole window and averages moisture during the window. This is an **after-the-fact replay**, not a forecast from an issue-time weather record. The source files record start/end clock times and EPSG:32629, but the raw source progression, weather availability at issue time, suppression actions and observed unknown/unburned masks were not independently verified. Follow-up polygons are treated as burned truth on modeled burnable cells. Any suppression of the real fires would ordinarily shrink observed area relative to an unsuppressed simulation, so suppression alone is not an obvious explanation for this underprediction.

## Physical units and propagation rules

`fireline/snapshot.py:11-19,124-127` defines 100 m cells, ten-minute reporting, wind components in m/s and wind change times in minutes. `fireline/engine.py:32-49` computes axial distance 100 m and diagonal distance 141.42 m. Fuel base spread is in m/min; travel time is distance divided by m/min. The wind projection uses m/s and `wind_coef=0.1783`, which is dimensionally s/m. The slope uses elevation difference divided by horizontal distance. In a checked real edge, 100 m crossings took 14.96–25.29 minutes; a diagonal 141.42 m crossing took 19.52 minutes. The outputs correspond to 0.066–0.121 m/s, so no factor-of-60 or diagonal-distance error was found in these probes.

`fireline/engine.py:53-86` maintains a priority queue of arrival times and allows multiple transitions within one ten-minute reporting interval. The proposed one-cell-per-step cap is **ruled out** by the update rule. Wind is selected at the source ignition time and then holds for that crossing. A cell makes one stochastic attempt toward each neighbor when it ignites. The engine does not check source burn duration before a crossing completes, even though `burn_min` is used in `fireline/world.py`. That is a **confirmed model inconsistency**, but its direction would allow extra rather than too little spread. The effect of one attempt per edge and using a static moisture field across an event is an unmeasured hypothesis.

## Two failing tests

**Saved demo replay.** `tests/test_demo.py:6-13` compares a fresh `demo.play()` with `runs/demo_fire.json`. The saved run says Fireline burns 43 ha and contains at minute 530. Two current replays independently produced 39 ha and containment at minute 480, with byte-identical output hashes. Nearest dispatch stayed at 100 ha. The first changed saved call is an attack at minute 240 versus minute 270 in the replay. The fresh runs are deterministic here. The previous review also replayed the original demo-source revision and obtained 39 ha. **Confirmed failure:** the saved fixture is inconsistent with this environment's replay. **Unresolved root:** the original fixture's generating environment and planner trace were not recorded at the first differing decision. Candidate explanations are a prior numerical/runtime change or stale fixture. No evidence supports changing the assertion or overwriting the fixture yet. A targeted trace should compare observed state, candidate scores and tie order at minute 240 on the original generating environment.

**Wind response deadline.** `tests/test_server.py:69-82` measures elapsed wall time from the wind POST through a WebSocket update and requires under 3 seconds. The original web test client stalled on this sandbox's idle event loop. `run_wind_test.py` supplies a 5 ms wakeup without changing the test assertion or application. That run reproduced failure at 3.027 s for fire 21, with correct new plan time. The earlier M0 run measured 3.04 and an isolated run 3.45 s. A direct `Session.wind` probe at minute 160 took 1.525 s, of which `Planner.decide` took 1.351 s. Each world's `change_wind` took about 0.004 s, and ignition prediction about 0.004 s. The endpoint also serializes a full state, recomputes risk and publishes it over a WebSocket in `fireline/server.py:181-195,297-302`; the test runs playback concurrently. **Confirmed:** latency exceeds the hard gate in this environment, and planning is a major component. **Unresolved:** the exact contribution of state serialization, scheduling and host load to the remaining elapsed time. Instrument these spans under the full test and collect repeated warm/cold latency distributions before changing code or the budget.

## Proposed fixes, in order, for a later authorized sprint

1. Resolve observation matching first. Recheck vector geometries, initial/follow-up rasterization on a common support, timestamp and timezone, fuel-mask exclusions and unknown pixels. Match weather available at the chosen issue time. Obtain local progression and suppression records. Retire these 48 incidents from any final holdout role.
2. Trace why the all-success travel-time bound misses 4,630 observed cells. For representative incidents, map earliest arrival versus observed time and isolate fuel class, moisture, wind, slope, connectivity and missing spotting contributions. Test units and rules on controlled fixtures before modifying any parameter. Keep both area bias and spatial agreement as outcomes.
3. Fix the source-duration inconsistency if a physically justified burn-duration rule is selected. Quantify its impact. It is not expected to raise the area ratio.
4. Reconstruct the saved demo environment or record a full decision trace at the first divergence. Only then decide whether source behavior or fixture provenance needs correction.
5. Profile the whole wind POST and WebSocket publication path during playback. Address the measured bottleneck while preserving the three-second requirement unless the official brief establishes a different budget.

**Gate decision:** diagnosis complete with a conditional physical cause and known data limits. No candidate, metric change, retraining or promotion. M0's missing official contract remains blocked; this sprint does not qualify M1 or M2.

## Reproduction

From the repository root, use the existing Python 3.12 environment and pinned requirements. `audit.py` asserts the frozen config and result hashes. The physical probe uses the saved initial fire and the frozen `earliest` function. It does not change engine parameters.

```bash
PYTHONPATH=. .venv/bin/python docs/diagnostic_sprint/audit.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/fireline_diag_jit PYTHONPATH=. .venv/bin/python docs/diagnostic_sprint/probes.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/fireline_diag_jit PYTHONPATH=. .venv/bin/python docs/diagnostic_sprint/replay_probe.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/fireline_diag_jit PYTHONPATH=. .venv/bin/python docs/diagnostic_sprint/run_wind_test.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/fireline_diag_jit PYTHONPATH=. .venv/bin/python docs/diagnostic_sprint/timing_probe.py
```

The scripts write `summary.json`, `event_audit.csv`, `physical_bounds.csv`, both `demo_replay_*.json`, `timing.json` and logs in this folder. Repeating wall-clock timing on another host may produce a different result.
