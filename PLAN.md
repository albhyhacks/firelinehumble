# Build plan

Six modules, in order. After Module 4 there is a working demo. After Module 5 every requirement
in the brief is covered. Module 6 is polish.

If time runs short, cut in this order: 3D view, self-correcting forecast, Nilgiris map.
Never cut: the planner test, the importer, the ignition model, the offline check.

---

## Module 1 - Fire world

**Goal:** a believable, repeatable fire on a map.

**Tasks**

- [x] 1.1 `config.yaml`, project skeleton, `pytest` running.
- [x] 1.2 `snapshot.py`: one `.npz` + JSON format. Layers: elevation, fuel class, vegetation density (0-1),
      moisture, water/non-burnable mask, cell value, wind by time, unit start positions, label per layer.
      Validate shape, range, units, finite values and time order. Reject bad files with a clear message.
- [x] 1.3 Synthetic map generator from a seed: hills, mixed fuels, changing wind, ignition point.
- [x] 1.4 `engine.py`: Numba function, stateless:
      `simulate(snapshot, wind_by_step, cut_time, seed, t_end) -> ignition_time[64,64]`
- [x] 1.5 `forecast(...)`: same engine, but starts from observed ignition times at `now`.
      Neighbours that should already have ignited but did not are treated as failed attempts.
- [x] 1.6 PNG preview script for one fire.

**Engine**

Use a priority queue of ignition events. When a cell ignites, test its 8 neighbours:

- `speed = base[fuel of source] * wind * slope * damping`, in m/min, limited to 0.01-100
- `wind = exp(0.1783 * w)`, where `w` is wind in m/s along the spread direction, limited to 0.01-10
- `slope = exp(+/-3.533 * tan(angle)^1.2)`, plus uphill and minus downhill, limited to 0.01-10
- `r = moisture / 0.30`, `damping = 1 - 2.59r + 5.11r^2 - 3.52r^3`, limited to 0-1; zero when `r >= 1`
- `g = clip(wind * slope, 0.3, 3)`
- `chance = (1 - (1 - p[fuel of target] * density)^g) * damping`. Spread if the hashed random number is lower.
  Moisture, damping and density are read at the target cell.
- If it spreads, ignition time = now + distance / speed.
- When an event fires, skip it if the cell has burned or was cut at or before that time.

| Fuel | base (m/min) | p | burn time (min) |
|---|---|---|---|
| 1 grass | 2.0 | 0.475 | 30 |
| 2 shrub | 2.3 | 0.375 | 60 |
| 3 dry forest | 2.3 | 0.30 | 120 |
| 4 plantation | 3.3 | 0.35 | 120 |
| 5 shola (evergreen) | 1.0 | 0.25 | 120 |
| 0 non-burnable | 0 | 0 | 0 |

These are starting values, not Nilgiris measurements. State: unburned, burning (within burn time),
burned, cut. All of it is derived from `ignition_time` and `cut_time`.

**Done when**

- [x] West wind pushes fire east. Fire climbs faster than it descends.
- [x] Wetter fuel gives both slower and smaller fires.
- [x] A cell cut before its ignition time never burns.
- [x] Same inputs give identical output. Ignition times up to 360 min are the same whether `t_end` is 360 or 720.
- [x] A cut made at time t changes nothing that ignited before t.
- [x] 3,500 six-hour fires run in under 2 seconds on a laptop.

---

## Module 2 - Crews and fair testing

**Goal:** two simple tactics, compared properly.

**Tasks**

- [x] 2.1 `units.py`: states idle, travelling, cutting, resting. Start values: 2.4 km/h travel,
      10 min per 100 m cell cut, rest 30 min after 8 cells. Steeper ground is slower.
      Units route around water, burning cells and cells about to burn.
- [x] 2.2 `world.py`: 10-minute loop that applies wind, publishes a read-only observation, takes orders,
      moves units, records `cut_time`, and writes an append-only log.
- [x] 2.3 `policies.py`: `none` and `nearest` (each free unit cuts the nearest unclaimed cell next to the fire).
- [x] 2.4 `experiment.py`: run policies over seeds in parallel; save CSV and JSON.
      Crews start 120 min after ignition. Runs end at 720 min.
- [x] 2.5 Metrics: burned ha, containment time, cells cut, distance, prevented ha, edge reached.

**Definitions**

- Contained: no cell can still ignite. Make this a config option, since the organisers may define it differently.
- Fires that die before crews start are excluded for every policy. Uncontained fires are reported separately.

**Done when**

- [x] Two units never take the same cell, never enter fire, and always respect rest and capacity.
- [x] A run can be replayed exactly from its log.
- [x] `none` vs `nearest` on dev seeds produces a table of average, worst tenth, wins, losses and contained.

---

## Module 3 - The planner (the winning part)

**Goal:** choose between attacking and falling back, and explain it.

**Tasks**

- [x] 3.1 Choices: keep current plan; direct attack (same rule as `nearest`); cut a line. Lines are arcs around
      the fire: 12 headings x stand-off 1, 2, 4, 7 cells x half-width 40, 75, 110 degrees, plus a full ring.
      Lines must be 4-connected, or fire leaks through diagonal gaps.
- [x] 3.2 Split each line between units (`scipy.optimize.linear_sum_assignment`). Drop lines that cannot be
      finished before the forecast fire arrives.
- [x] 3.3 Score every choice with `forecast` for 6 hours: current wind held steady, 24 random fires,
      same 24 for every choice. Score = value burned + a small cost per cell cut.
      Simulate direct attack step by step, because its targets change as the fire moves.
- [x] 3.4 Replan every 30 min, when the wind changes, or when all units are free.
      Switch plans only for a gain of at least 3%.
- [x] 3.5 Explanation: choice, runner-up, hectares saved against no action, share of forecasts where it held.
      Run the chosen plan again with varied winds to show confidence only.

**Done when**

- [x] Leak test: changing the world's future wind does not change the decision made now.
- [x] A decision takes under 2 seconds.
- [x] Tune on dev seeds only, then freeze `config.yaml`.
- [x] **GATE on test seeds 1000-1099, 6 units:** average burned area is lower than `nearest`, and the worst
      tenth is no worse. Give a 95% bootstrap range.
- [x] Repeat with 3 units, and with crews at half and double speed. Record all results, including losses.

If the gate fails: report why, and make one improvement using dev seeds only. Then use fresh seeds 2000-2099.
If that fails too, present Fireline as a tool that shows which tactic suits which fire.

---

## Module 4 - Demo screen

**Goal:** a judge understands it in ten seconds.

**Tasks**

- [x] 4.1 `server.py`: FastAPI. REST for commands, WebSocket for numbered state updates.
- [x] 4.2 Two maps side by side with the same fire: `nearest` on the left, Fireline on the right.
      Show terrain shading, fuel, fire, cut lines, units, and a risk overlay that can be switched on.
- [x] 4.3 Controls: scenario, play, pause, speed, change wind, approve, edit or reject a plan, auto mode.
- [x] 4.4 Decision panel: "ATTACK" or "FALL BACK", the reason in one sentence, runner-up, hectares saved, confidence.
- [x] 4.5 Live counters for each side, and a results page built from saved runs, losses included.

**Done when**

- [x] The whole demo runs with the network off, from one command.
- [x] Changing the wind while it plays triggers a new plan on screen within 3 seconds.
- [x] Readable on a projector: large text, and colours that work for colour-blind viewers.

---

## Module 5 - Data and AI

**Goal:** read the organisers' unseen file, and meet the predictive requirement honestly.

**Tasks**

- [x] 5.1 `importer.py` with a YAML settings file: column names, units, grid size, coordinates, file type
      (CSV, JSON, NPZ, GeoTIFF). Handles duplicates, gaps, mixed units and mixed date formats.
- [x] 5.2 Data quality report: what was wrong, what was fixed, what was assumed. Missing layers use declared
      defaults with a visible warning.
- [x] 5.3 Five deliberately messy test files, made by a teammate who does not share the answers.
      (Made by a script with hidden random choices instead, at the user's request. Weaker, see `PROGRESS.md`.)
- [x] 5.4 `ai.py`: gradient-boosted ignition risk from weather, moisture, fuel, slope and roads.
      Split by event or year, never by random cell. Report precision-recall and calibration.
      Cells with no satellite detection are unlabelled, not safe. If only synthetic labels exist, say so on screen.
- [x] 5.5 Vulnerable regions = chance of burning in 6 hours x cell value. Idle units wait near high ignition risk.
- [x] 5.6 **GATE, optional:** self-correcting forecast. Compare predicted and observed spread, then adjust speed per
      fuel (0.5x to 2x). Test in worlds whose true fuel speeds differ from the planner's. Keep it only if it wins.
- [x] 5.7 Nilgiris snapshot from the team's data package, if the files are ready.

**Done when**

- [x] An unfamiliar file loads by editing the YAML only, in under 10 minutes.
- [x] A broken file gives a clear message, never a crash.
- [x] The ignition model runs offline and its held-out score is saved.

---

## Module 6 - Win the room

**Goal:** polish, proof and a safe demo.

**Tasks**

- [x] 6.1 Pick and save the demo fire. Note that it was chosen to show the difference.
- [x] 6.2 README and technical report: method, assumptions, results, limits, credits and licences.
- [x] 6.3 Clean-machine test: fresh install, network off, full demo.
- [x] 6.4 Record a backup video of the full demo.
- [x] 6.5 Optional 3D view of the same state. The demo must still work with it switched off.
- [x] 6.6 One-page answer sheet: What does the AI change? Where do crew numbers come from? How is this
      different from existing simulators? Was it tested on a real fire?

**Done when**

- [ ] A teammate who did not build it can run the five-minute demo from the README.

---

## Module 7 - Prove it and make it useful

**Goal:** back the pitch with evidence, then answer "how long do I have?" and "how many crews do I need?".

**Tasks**

- [x] 7.1 Always attack and always fall back, with the same planner, against Fireline. Rule set before the run: the claim
      "choosing helps" holds only if the 95% range of hectares saved against the better of the two is above zero on seeds
      1000-1099 with 6 crews. Development fires first, test fires once, no tuning on the result.
- [x] 7.2 Replay the first hours of two real fires (Monchique 2018, Vila Real 2022) without changing any setting.
      Report overlap and area, good or bad.
      Fixed before any score was seen: first mapped window of each fire (Monchique 13:30 to 17:00, Vila Real 07:00 to 11:40),
      the later same-day map as an extra; 200 random fires, no crews; land cover of 2018 (before both), ERA5 wind.
      "Right size" means the real area lies in the middle 90% of simulated areas. "Useful shape" means the overlap (IoU)
      of cells burned in half the fires or more beats a circle of the real area around the start. No setting changes after.
- [x] 7.3 Decision deadline: how long attacking still works. Checked against simulated fires where crews start late.
      Rules set before the run (development fires, advice asked at 2 hours). Cost of waiting is shown only if the average
      forecast cost of a 60 minute wait is inside the 95% range of the real one, and the rank correlation over fires is
      above 0.5. A deadline ("attack until ...") is shown only if, on fires where the call flips after a wait, attacking
      after that wait really burns more than falling back (95% range above zero).
- [x] 7.4 How many crews are enough: forecast result for fewer crews, and crew-hours saved in tests.
      Rule set before the run: sending the advised number must save 20% of crew-hours or more, and the 95% range of extra
      hectares burned must stay below 1 ha on average.
      First try (a fixed number for the whole fire) failed on development fires: +3.09 ha (0.38 to 6.96). Second and last
      try, same rule: the rest wait in reserve, the question is asked again every 30 minutes, and more are called if needed.
- [x] 7.5 Containment time, line cut and distance walked on the results page and in the report.

**Done when**

- [x] Every result above is saved in `runs/` and reported, including those that went against us.

### 7.6 Learn from many real fires

Fixed before any of these fires was scored. PT-FireSprd v2, 155 fires. Fires of 2015 to 2021 are for tuning; 2022 to 2024 are opened once, at the end.
Monchique 2018 and Vila Real 2022 were already seen: the first stays in tuning, the second is left out.
One window per fire: the first dated one, 1 to 14 hours, confidence flag 2 or more, at least 10 new cells, inside one 6.4 km map.
Moisture is the mean over the window. Land cover is from before the fire (2012 or 2018). No crews, which the real fires had.
Scores per fire, over cells that can burn and were not burning at the start: average precision, ROC AUC, overlap at chance 50%, Brier,
simulated/real new area and front distance. Compared with a distance-only guess. Main score: mean average precision minus that of the guess.
A change is kept only if it helps on tuning fires it was not fitted on (by leaving out whole years).
Final test passes if the 95% range of the main score is above 0 and the median area ratio is between 0.5 and 2.

- [x] Build the fires and the split
- [x] Score the present engine and the physics branch on the tuning fires
- [x] Improve damp fuel and the spread of sizes, checked by leaving out whole years
      Rule set before the runs. Tried on the dry-day speeds: hourly moisture or not; damping of the chance of spread to the
      power 1, 0.5 or 0 (it already slows the fire); chance of spread times 1, 1.5 or 2; speed times 0.5, 0.75 or 1.
      Choice: highest mean average precision among settings with median area ratio 0.5 to 2. Each year is scored with the
      setting chosen on the other years. Kept only if the 95% range of the gain over the dry-day speeds is above 0 and the
      damp fires (7.5% moisture or more) come closer in size. Known bias: the data only has large fires, so a chance of
      spread fitted to it is too high for fires that die out early.
      First try FAILED this rule: gain 0.003 (-0.003 to 0.010), damp fires no closer (runs/real_tune_damp_1.json).
      Second and last try. Its rule was written after seeing the first, because average precision only ranks cells and ignores
      size. Tried: hourly moisture or not; damping power 0.25, 0.5 or 0.75; speed times 0.35, 0.5, 0.65 or 0.8; 200 fires each.
      Choice: smallest median size error (factor between simulated and real area) among settings whose mean average precision is
      at most 0.02 below the dry-day speeds. Again each year is scored with the setting chosen on the others. Kept only if the
      95% range of the cut in size error is above 0, damp fires also come closer, overlap does not fall, and the average
      precision range stays above -0.03. The final test fires stay closed until the engine is frozen.
      Second try FAILED one of the four checks (average precision range down to -0.040). The others passed. No third try.
      Candidate for the final test, chosen by the user despite the missed check: dry-day speeds times 0.5 and damping power 0.5
      on the chance of spread, without hourly moisture (it added almost nothing). On the tuning fires, not left out: average
      precision 0.422, overlap 0.219, median area 1.13, size error 1.94. The final test runs once on the frozen `physics`
      commit, with the pass rule at the top of 7.6, and is reported whatever it says.
      Frozen: `physics` 955dfb4 with `run.speeds: dry`; tuning scores reproduced. The app's present engine is scored once on the
      same fires as a reference only. It cannot change the verdict or any setting.
      Result: FAILED. Average precision passed (0.414 against 0.227, gain 0.12 to 0.25), size did not (median area 2.33 of the
      real one, limit 2). These 48 fires are now used up.
- [x] Final test on the 48 fires of 2022 to 2024, once

---

## When the organiser data arrives

Import, check the quality report, run all policies, save, report. Do not retune.
