# Fireline model review

20 December 2026 · main at `984b1a6` · [Open the interactive replay](replay.html) · [Browse all 732 tracked files](inventory.csv)

**Best-supported use** is exploring candidate crew plans in simulation and ranking places for further investigation in the Nilgiris. The largest gap is the spread engine. In 48 historical replays its median simulated-to-observed new-area ratio was 0.102. Using that engine to estimate when a fire will reach people could give them far too much apparent time. Keep this prototype out of operational dispatch and evacuation decisions.

## See the model work

Open `replay.html` in a browser. It is self-contained. Move the time slider back to hour two, choose **Initial spread forecast**, then press **Play**. The yellow areas show where the fire could spread without further intervention. Red shows the simulated area burned under each tactic. Cyan shows completed firebreaks. Change to **New-fire risk ranking** to see how a different question produces a different map.

| Fresh run with six crews | Nearest crew at 12 h | Fireline at 12 h | First decision |
|---|---:|---:|---|
| Fire 29, selected demo | 100 ha | 39 ha | Cut 400 m out, northeast |
| Fire 55, counterexample | 39 ha | 44 ha | Cut 700 m out, east |
| Ooty, imported map | 5 ha | 5 ha | Cut along the eastern edge |

For Fire 29 the teams both start with 11 ha burned. At hour two, planning forecasts 41.9 ha by hour eight with the chosen line, 43.0 ha with direct attack and 63.2 ha with no further action. Those are averages of simulated futures. At hour four both teams have reached 30 ha. By hour six they diverge to 58 versus 39 ha. Replanning, changing wind and one realized path explain why the end result need not equal the initial forecast. The three examples show how the software behaves and were deliberately selected for illustration.

To change wind or approve a plan yourself, start the full application from the repository root with the [installation instructions](../../README.md). Run `python -m fireline.server` in the project environment and open [the local app](http://127.0.0.1:8000). Switch off Auto approve before changing wind. The offline replay above only plays recorded runs.

## Four questions, four calculations

| Question | What answers it | How to read the output |
|---|---|---|
| Where might a new fire be detected? | [General trees](../../fireline/ai.py) or [Nilgiris forest](../../fireline/ai_region.py) | A daily detection estimate displayed relative to the highest cell on that map. A shade of 100 means the highest score. |
| Where could this incident spread? | [Spread engine](../../fireline/engine.py) and [rollouts](../../fireline/rollout.py) | Fraction of 24 six-hour simulations reaching each previously unburned cell with no further action. One simulation changes the estimate by about 4.2 percentage points. |
| What might be lost? | [Server](../../fireline/server.py) | Spread chance multiplied by relative land value. This index is sensitive to the map's value assumptions. |
| Which plan should the simulator choose? | [Planner](../../fireline/planner.py) | Mean additional land value burned plus a charge for cutting line. A smaller area can still lose if more valuable cells burn. |

The learned risk layer influences where crews wait **after containment**. The active attack decision comes from comparing simulated outcomes. The synthetic benchmark even constructs the planner without an ignition model in [experiment.py](../../fireline/experiment.py). Its hectares saved cannot establish the benefit of the trained classifier.

## What the trees learned

[Data preparation](../../tools/get_nilgiris.py) combines VIIRS detections, ERA5 weather, topography, vegetation and roads. The January–May sample uses nominal and high-confidence presumed vegetation fires. Nearby detections are clustered in space and time. The first observation is the label. The regional version also excludes earlier nearby activity within 2 km over the prior 30 days, outside the same event. Each year contributes 8,000 sampled background cell-days. Cloud screening cannot establish that every background cell was observed and fire-free.

The general model uses 13 features with 60 small boosted trees. Each successive tree corrects earlier errors. Training uses 2012–21, selection and calibration use 2022–23. The Ooty model adds 22 inputs covering fire history, recent activity, vegetation, terrain, weather windows and calendar. It compares models using earlier years to predict each year from 2017 through 2023. The selected **Extra Trees** model averages 300 randomized trees fitted through 2023. Each tree sends a row through feature thresholds to a leaf containing examples with similar features. Calibration adjusts the combined score for the heavy sampling of detections relative to ordinary cell-days.

### Independent scoring of both saved models

| Test on 2024–25 | General | Ooty regional |
|---|---:|---:|
| Detections / sampled rows | 386 / 19,686 | 244 / 16,244 |
| Average precision (AP) | 0.0492 | 0.0970 |
| Sample positive fraction, a random-ranking reference | 0.0196 | 0.0150 |
| ROC AUC | 0.7031 | 0.8330 |
| Above the 95th percentile of background scores | 72 / 386 | 91 / 244 |
| Weighted predictions vs detections per million cell-days, saved calibration | 1.52 vs 2.29 | 1.38 vs 1.51 |

AUC 0.833 means a random detected example outranks a random background example about 83% of the time, counting ties half. It does **not** mean the model predicts 83% of fires correctly. AP summarizes precision across recall levels, and depends on sampling. On the regional table, the threshold selected 91 detections and 800 sampled background rows. The remaining 153 detections were below it. Neither the resulting sample precision nor AP is an operational alert rate.

The fair comparison uses the **same 244 detections**. The earlier recipe obtained AP 0.0478 versus 0.0970 for Extra Trees. The saved weekly bootstrap interval for the improvement was 0.0237–0.0805. [Regional results](../../runs/ignition_region.json) also give same-day AUC 0.7866. In a separate check, 71 of 244 detections outranked at least 95% of their own day's sampled background cells. This 29.1% is more relevant for prioritizing today's patrols than 37.3% pooled across dates. The same-day comparison used a median of 62 background cells per detection and remains an approximation.

### What matters most to this fitted model?

I shuffled each group together across the 16,244 test rows, leaving other columns and the fitted model unchanged. Results average five permutations per group with random seed 45. Lower AP after shuffling indicates more reliance on the disrupted information.

| Shuffled group | AP after shuffling |
|---|---:|
| Nothing | 0.0970 |
| Earlier years' fires within 1, 3 and 8 km scales | 0.0404 |
| Regional and nearby fires 4–30 days earlier | 0.0694 |
| Rain and atmospheric dryness windows plus current vapor pressure deficit | 0.0851 |
| Day of year and weekday | 0.0893 |
| Road distance | 0.0939 |
| Wind speed | 0.0946 |

Local history carries substantial information. This might include persistent reporting patterns and recurring human activity. Shuffling can break correlations, so these are diagnostic results, not causal effects. The wind result concerns new detections only. Wind directly drives spread in the simulator.

### A separate experiment in training/

The [regional benchmark](../../fireline/regional_next.py) scales six inputs and fits logistic regression to a 2023 MODIS detection label. The inputs are vegetation greenness, aspect, built-up density, forest, fragmentation and road density. Geographic columns separate training, validation and eastern test blocks with ten-column gaps. I matched all ten B01 file checksums to the manifest and reran selection using the local source rasters. The output matched [results.json](../../training/next-run/results.json) exactly.

On 263,104 test pixels, 1,279 detections give 0.486% prevalence. AP was 0.00652, AUC 0.5664 and the top 5% captured 10.24%. Its mean score of 1.13% was about 2.3 times the observed rate. Its Brier error of 0.004893 exceeded the constant test-prevalence diagnostic of 0.004838. That constant uses hindsight. The earlier logistic run already scored AP 0.00651 and identical top-5% recall. Keep this as a spatial benchmark. It has no daily forecast horizon and is absent from the running app. [Saved transfer comparison](../../runs/model_comparison.json) also favors the general daily model on 319 shared detections, AP 0.0494 versus 0.0172. That comparison changes the regional model's target and was not rerun here.

## How fire moves and crews respond

1. [Importer](../../fireline/importer.py), [geography](../../fireline/geo.py) and [snapshot](../../fireline/snapshot.py) convert layers to a common grid. [Synthetic maps](../../fireline/synthetic.py) use the same format. A 64 × 64 map at 100 m resolution spans 6.4 km per side. Each cell represents one hectare.
2. [Engine](../../fireline/engine.py) processes ignition events in time order. Each lit cell tries its eight neighbors. The destination's fuel probability and density affect whether spread succeeds. The starting fuel's base speed sets travel time. Wind along the path, slope and destination moisture affect both. Moisture at or above 30% blocks the crossing. A completed firebreak blocks an arrival at or after completion. The random draw is tied to the seed and directed cell pair, which permits paired comparisons.
3. [World](../../fireline/world.py) advances observations every ten minutes. Ignition times can fall between steps. Crew decisions see past and current wind and visible fire. An edge uses wind when the source ignites. An in-progress crossing does not continuously respond to shifting wind. Fuel burn duration affects danger and display, but the engine has no explicit check requiring crossing time to be shorter than the source's burn duration. Review that assumption before tuning fuel rates.
4. [Planner](../../fireline/planner.py) holds current wind steady and simulates 24 futures. It proposes rings and arcs 100, 200, 400 and 700 m out, assigns crews and screens completion against early forecast arrivals. Up to eight candidates get full crew simulations alongside direct attack and the existing plan when applicable. Each plan uses the same random futures. The score sums newly burned value normalized by mean land value plus 0.05 per newly cut cell. The planner normally requires a 3% improvement to switch. It revisits plans after 30 minutes, a wind vector change over 2 m/s or completion with idle crews.
5. [Crew rules](../../fireline/units.py) assume 40 m/min on flat ground, 10 minutes per 100 m cut, slope penalties, 30 minutes of rest after eight cells and a nominal ten-minute safety margin. These values are simulation assumptions. [Advice](../../fireline/advice.py) estimates the cost of delay by replaying later starts. The wind-variation check describes stability under selected perturbations. It cannot certify safety.

## How strong is the evidence?

**Synthetic dispatch.** I recalculated the paired results from [the six-crew CSV](../../runs/gate_6_crews.csv). Of 100 seeds, 35 had no further ignition after the two-hour start in the no-action run and were excluded for every policy. Among the remaining 65, nearest dispatch averaged 16.03 ha and Fireline 12.42 ha, a 22.6% relative reduction. The saved 95% bootstrap interval for the mean saving is 1.51–6.60 ha. Fireline won 29, lost 11 and tied 25. Median saving was zero. Seed 1015 supplied 78 of 235 ha saved. Excluding it leaves 2.45 ha average saving. Seed 1018 lost 5 ha. I reanalyzed the existing runs without rerunning those seeds.

**What contributes the gain?** [Restricted tactic runs](../../runs/test_choice.txt) show that with six crews, allowing the planner to choose improved the mean by only 0.29 ha over the fallback policy, interval −0.37 to 0.86. With three crews the improvement was 1.62 ha, interval 0.22–3.25. Planning a line accounts for much of the observed advantage. The fallback baseline can still attack if no feasible line exists.

**Historical spread.** I reran [the scorer](../../tools/score_real_fires.py) on 48 Portuguese fires from 2022–24, 200 simulations each. The result matched [the reference JSON](../../runs/real_final_reference.json) byte for byte. Evaluation excludes already burning and nonburnable cells and uses the first available follow-up perimeter. These are no-crew simulations of historical incidents where suppression may have occurred.

| Method | Mean AP | Mean ROC AUC | Mean overlap | Median predicted / observed new area |
|---|---:|---:|---:|---:|
| Running application | 0.211 | 0.647 | 0.042 | 0.102 |
| Distance ranking / equal-area circle | 0.227 | 0.915 | 0.155 | Circle receives true area |
| [Experimental physics, saved only](../../runs/real_final.json) | 0.414 | 0.934 | 0.212 | 2.326 |

Overlap is intersection divided by union, using a 50% burn threshold for the model. Distance ranking does not require the true area, while the circle overlap baseline does. The app beat distance on AP for only 17 of 48 fires. The experimental variant improved ranking but overpredicted size beyond the planned upper limit of 2. Its mean Brier error was 0.036 versus 0.032 for predicting no new spread, another sign that ranking and reliable probabilities differ. The experimental branch is absent from this checkout. A patch in `runs/damp_fix/` assumes a different engine. Avoid presenting its results as current app behavior.

## Research checks and recommended changes

1. **Build an honest forecast test.** Daily maximum temperature and wind, minimum humidity, and rolling rain and atmospheric dryness through the detection day are in [history generation](../../tools/get_nilgiris.py). They may only be known after the fire was observed. Freeze an issue time, use archived forecasts available then, and rebuild rolling variables with an explicit cutoff. Compare against previous-fire density alone and a local fire-weather baseline. The [Forest Survey of India's pre-fire system](https://fsiforestfire.gov.in/Home/PreFireDetails) describes regional thresholds and 5 km gridding. Compare at a common scale.
2. **Respect detection resolution.** [NASA FIRMS explains VIIRS and MODIS pixel sizes](https://wiki.earthdata.nasa.gov/spaces/FIRMS/blog/2022/07/24/259818054/How%2Bto%2Bcustomize%2Bthe%2Bfires%2Bdisplayed%2Bin%2BFIRMS). A nominal 375 m VIIRS pixel spans multiple 100 m simulation cells. Test neighborhood detection and event-level recall using coverage masks and local incident logs. Report false alerts per day and reliability by season. [Saito and Rehmsmeier](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432) explain why precision–recall measures matter for rare events.
3. **Fix the path from training to the screen.** [Ooty inference](../../fireline/ai_region.py) matches elevation alone, reuses inputs for 31 March 2024 and replaces only wind speed. [Session](../../fireline/server.py) initializes this layer from the first wind and refreshes on manual changes. Scheduled changes during ordinary ticks do not update it. Training expects daily maximum wind, whereas the UI supplies a scenario speed. Bind inputs to place, date and source hashes, distinguish scenario weather from forecasts, and show the timestamp. Hold out entire districts as well as years. Land cover from 2021 and greenness from 2019–21 are reused for earlier development years.
4. **Validate local fire behavior before optimizing dispatch.** The wind term agrees with the empirical [PROPAGATOR paper](https://www.mdpi.com/2571-6255/3/3/26). Borrowing a coefficient cannot validate local fuel speeds. [PT-FireSprd](https://essd.copernicus.org/articles/15/3791/2023/essd-15-3791-2023.html) reconstructs Portuguese large-fire progression from multiple sources. Obtain time-stamped Nilgiris perimeters, weather and suppression logs. Check area ratio, front arrival error, spatial overlap and probability calibration by wind and moisture on new events. Include uncertain fuel rates, wind changes and spotting. Keep the already examined 48 fires for regression checks and reserve new incidents for confirmation.
5. **Resolve the replay mismatch before refreshing claims.** The [saved demo](../../runs/demo_fire.json) reports 43 ha and containment at minute 530. The current run produced 39 ha and minute 480. The first changed entry in the saved tactic sequence was an attack at minute 240 versus 270. Replaying the original demo revision `c49282e` here also produced 39 ha. The cause is unresolved. Compare the original runtime and numerical environment, log candidate scores and assignments at the first divergence, and retain the previous fixture until explained.

## Repository coverage and verification

The [file inventory](inventory.csv) includes the path, size, SHA-256 and a structural summary or binary signature for each tracked file at the reviewed revision. It excludes Git internals, generated caches and the review itself. Counts below refer to original tracked files.

| Area | Files | Role |
|---|---:|---|
| Root | 8 | Setup, version pins, configuration, planning and progress |
| fireline | 21 | Inference, simulation, training, policies, visualization and service |
| data | 455 | App artifacts, example, Ooty layers, Nilgiris tables and Portuguese incidents |
| datasets | 83 | Dataset registry, alternatives, samples, scenario designs and templates. Proposed ConvLSTM pretraining is outside the active model path. |
| training | 4 | Regional benchmark manifest, experiment notes, results and serialized estimator |
| tools | 12 | Preparation, scoring, replay, recording and robustness checks |
| tests | 61 | Test modules, map fixtures and five messy import packages |
| runs | 79 | Saved comparisons, timing, historical scores and experimental patches |
| web | 5 | HTML, styling, client logic, terrain and forest rendering |
| docs | 4 | Prior report, FAQ, screenshot and demo video |

I inspected model and execution paths in detail, parsed all Python modules, read table structures and arrays, and inventoried media and other binaries. This was not a manual review of every data row or video frame. All nine present Nilgiris manifest files matched their checksums. The two untracked regional intermediate arrays are absent, so the raw geographic pipeline was not rebuilt. I reused an existing Python 3.12.16 environment with the pinned packages and cached Rasterio for B01. No tracked source, saved model, benchmark or fixture was overwritten.

### Reproduce the review

From the project root, with the pinned requirements installed, run the following commands. Only load trusted joblib files. Use a fresh output directory for historical scoring. The check script reads both pretrained artifacts, calculates ranking metrics and repeats the feature shuffles. Historical scoring reuses previously evaluated test data and should remain separate from tuning.

```bash
python docs/review/check_scores.py
python -m pytest -q
python -c 'from fireline.demo import play; print(play())'
python tools/score_real_fires.py /tmp/fireline_reference_check.json --final
```

The default test run stalled entering Starlette's TestClient after 125 tests. I ran the remaining 47 non-client tests separately and used a temporary 5 ms event-loop wakeup for the 12 client tests. No application code or assertions changed. Across these batches 182 of 184 tests passed on the first attempt. The demo mismatch reproduced separately. The other failure was a 3.04 s response against the 3 s wind-change target during concurrent work. The isolated rerun also missed the target at 3.45 s. The plan matched the correct simulation time. Treat this timing result as environment-specific.

The replay uses actual ignition and cut times and the last decision available at each step. I checked both maps against all 61 recorded area counts in each of three runs and exercised the JavaScript with a stub canvas. I did not visually verify the page in a browser.
