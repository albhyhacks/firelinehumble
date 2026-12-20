# Fireline: technical report

Every number comes from a saved run in `runs/`. Losses are included.

## 1. Method

**Fire.** Each burning cell may light its 8 neighbours. Speed is the fuel's base speed times wind, slope and moisture factors:
wind `exp(0.1783 w)`, slope `exp(3.533 tan(a)^1.2)`, moisture `1 - 2.59r + 5.11r² - 3.52r³` with `r` = moisture / 0.30.
Wind and slope forms are those of the PROPAGATOR model [1]; the moisture curve is the one in Rothermel's fire model, checked against
the US Forest Service's Behave code [2]. The engine is our own. Random numbers depend only on fire, cell and neighbour, so every tactic
meets exactly the same fire.

**Crews.** They walk around fire and water, slower on slopes, cut one 100 m cell at a time, rest 30 minutes after 8 cells, and keep
10 minutes of spare time before fire could arrive. They start 2 hours after the fire.

**Planner.** Every 30 minutes, or when the wind changes by 2 m/s, it
1. plays 24 random future fires from what is visible now, holding the present wind;
2. draws lines at 1, 2, 4 and 7 cells from the fire in 12 directions, and drops those the crews could not finish in time;
3. plays the best 8 lines, direct attack and the present plan with crews moving, all on the same 24 fires;
4. takes the one that loses the least land value. It leaves the present plan only for a gain above 3%.

It never sees the future wind, the fire's random numbers or hidden fuel speeds. A new plan takes about one second.

**New fire risk.** Gradient-boosted trees learn from VIIRS satellite fire detections around the Nilgiris (1,578 fires, 2012 to 2021), with weather,
dead fuel moisture, plants, slope and road distance. Size and calibration use 2022 and 2023. It is scored on 2024 and 2025.
Vulnerable areas are the chance of burning within 6 hours times land value. Crews wait near risky, valuable land once a fire is held.

**Data.** The importer reads CSV, JSON, NPZ, ASC and GeoTIFF from a settings file. It handles gaps, repeats, mixed units, dates and
projections, and reports what it fixed or assumed. Every layer is labelled organiser, observed, modelled or synthetic.

## 2. Results

**Main test:** synthetic fires never used for tuning (seeds 1000 to 1099), one frozen setting. 35 of 100 died out before crews
started and are left out for every tactic. Gains are hectares saved against the nearest-crew rule, with a 95% range.

| Case | No action | Nearest crew | Fireline | Gain | Wins / losses / ties |
|---|---|---|---|---|---|
| 6 crews | 55.6 | 16.0 | **12.4** | 1.5 to 6.6 | 29 / 11 / 25 |
| 3 crews | 55.6 | 28.1 | **16.6** | 6.2 to 17.9 | 38 / 8 / 19 |
| 6 crews, half speed | 55.6 | 40.0 | **29.0** | 6.5 to 16.0 | 37 / 11 / 17 |
| 6 crews, double speed | 55.6 | 8.8 | **8.2** | 0.3 to 1.0 | 17 / 5 / 43 |

With 6 crews the worst tenth of fires fell from 58.4 to 38.7 ha, and no crew was caught. One fire gave 78 of the 235 ha saved,
so the average leans on a few big fires.

**What choosing is worth.** The same planner, allowed only to attack or only to fall back, on the same 65 fires. The rule, written
first: with 6 crews the 95% range of the gain over the better fixed tactic had to be above zero. **It was not.**

| Case | Always attack | Always fall back | Fireline chooses | Gain over always fall back |
|---|---|---|---|---|
| 6 crews | 16.0 | 12.7 | 12.4 | 0.3, not certain (-0.4 to 0.9) |
| 3 crews | 25.3 | 18.2 | **16.6** | 1.6 (0.2 to 3.3) |

So most of the gain comes from planning a line further out, which nearest-crew dispatch and a planner that only attacks cannot do.
Choosing between the two adds a little, and clearly so only when crews are few.

**Time and effort**, same test. Fires both sides contained for time, all 65 for the rest.

| Case | Containment, min: nearest / Fireline | Line cut, km | Walked, km |
|---|---|---|---|
| 6 crews | 316 / **303** (saves 3 to 23) | 2.9 / 2.8, not clear | 22.4 / 22.1, not clear |
| 3 crews | 400 / **372** (saves 6 to 51) | 3.3 / **2.8** (saves 0.3 to 0.8) | 13.2 / 13.3, not clear |

At half and double crew speed none of the three differs clearly. Fireline burns less land with about the same effort.

**Two real fires, no setting changed.** Simulated without crews from the first mapped outline, 200 times each.

| Fire | After | Really burned | Simulated (middle 90%) | Overlap | Circle of the real size |
|---|---|---|---|---|---|
| Monchique 2018 | 3 h 30 | 208 ha | 26 (16 to 38) | 0.11 | 0.36 |
| Vila Real 2022 | 4 h 40 | 642 ha | 23 (13 to 35) | 0.01 | 0.19 |

**The simulator fails both checks.** The real fronts moved at 8 and 12 m/min, ours at 2.4 and 1.1. Stronger wind alone does not close the gap.
Both come from a record of large fires, the weather is a 25 km model, and fuels are assumed, but the fire speeds are clearly too low for
extreme fires. Both tactics face the same slow fire, so our comparison between them says little about such fires. The nearest test we
have is crews at half speed, where Fireline burned 29 ha against 40.

**105 more real fires.** To fix this we built a set from PT-FireSprd: 57 fires of 2015 to 2021 for tuning, 48 of 2022 to 2024 for one final
test. Faster speeds and a weaker effect of damp fuel were frozen first (branch `physics`, not in the app). One of four tuning checks was missed.

| 48 unseen real fires | Average precision | ROC AUC | Overlap | Median area, of the real one |
|---|---|---|---|---|
| Engine in the app | 0.21 | 0.65 | 0.04 | 0.10 |
| Guess: nearest cells burn first | 0.23 | 0.92 | 0.16 | given the real one |
| New fire physics | **0.41** | **0.93** | **0.21** | 2.33 |

**The new physics fails the final test on size.** It beats the guess clearly on where the fire goes (average precision gain 0.12 to 0.25), but
its fires are typically 2.3 times too large, and our limit was 2. Only 17 of 48 are within half to double the real size. The real fires
had crews and ours had none, which may explain part of it.

**The cost of waiting** shown in the app was checked on 69 development fires: for a 60 minute delay the forecast said 6.4 ha more, and
6.0 ha more burned (4.2 to 8.1). Rank correlation 0.58.

**Ooty map:** real ground, modelled weather, invented fire and crews, 82 fires per case.

| Case | Nearest crew | Fireline | Gain |
|---|---|---|---|
| Calm day, 6 crews | 5.68 | 5.67 | none (-0.13 to 0.17) |
| Calm day, 3 crews | 7.82 | **7.38** | 0.09 to 0.84 |
| Windiest day on record, 6 crews | 6.22 | **5.60** | 0.17 to 1.20 |
| Windiest day, 3 crews | 7.46 | 6.80 | not certain (-0.06 to 1.50) |

An earlier Ooty run on 80 other fires had Fireline slightly worse (5.56 against 5.36 ha).

**New fire risk**, on 386 detected fires from years it never saw: average precision 0.049 (0.034 to 0.069), a simple model 0.042,
guessing 0.020. The riskiest 5% of places and days held 19% of the fires, 15% for the simple model. A modest, real edge.
Its risk levels are about a third too low overall.

**New fire risk on the Ooty map** uses a newer model that also knows past fires, rain and dry air over past weeks, terrain and towns.
On 244 fresh fires of 2024 and 2025 (none seen within 2 km in the 30 days before), against the old recipe retrained on the same data:
average precision 0.097 against 0.048 (gain 0.024 to 0.081, guessing 0.015), AUC 0.83 against 0.72, and the riskiest 5% of places and
days held 37% of the fires against 21%. Do not compare this with the paragraph above: the fires and the table differ.

**Importer:** 5 of 5 packages with hidden random faults matched their answers. Of real map packages from another project [3], 2 of the first 4
put the fire in the wrong place without a warning. After the fix, 3 of 3 unopened ones were right.

**Tried and dropped:** a forecast that corrects its own fuel speeds (no clear gain) a more cautious planner (2 to 3 ha worse), a
deadline for attacking (not certain), and sending fewer crews (3.1 ha worse; with reserves called in, 18% fewer crew hours but up to 2.8 ha worse).

## 3. Assumptions and limits

- **Too slow against two real large fires** (section 2). All tactic results are simulations in our own engine, for both sides.
- Fuel speeds, crew speeds and cutting times are starting values, not Nilgiris measurements. Slope slowdown is a guess.
- If fuels burn faster than believed, crews do get caught: in a test with hidden fuel speeds, 33 times over 69 fires
  (50 with the nearest-crew rule). Fireline must not be used to send real people.
- Planning holds the wind steady. Spotting (flying embers), smoke, vehicles, water and aircraft are not modelled.
- "Contained" means no cell could still catch fire as far as can be seen. The organisers may define it differently.
- A satellite detection is when a fire was first seen, not where it began. No detection does not mean no fire.
- Ooty weather comes from a 25 km weather model cell, not a station. Land cover cannot tell plantation from shola, so the more
  flammable one is assumed.

## 4. Sources

1. Trucchia et al. 2020, PROPAGATOR, *Fire* 3(3):26, doi 10.3390/fire3030026
2. Behave, github.com/firelab/behave, `surfaceFireReactionIntensity.cpp`
3. Cell2Fire sample maps, github.com/cell2fire/Cell2Fire, used for import tests only and not copied here
4. Crew rates: Ortega et al. 2023, *Int. J. Wildland Fire* 32(11), doi 10.1071/WF22087; walking: *Fire* 2020, 3(3):52

Map and weather sources with licences: [data/nilgiris/README.md](../data/nilgiris/README.md) and [data/real_fires/README.md](../data/real_fires/README.md).
