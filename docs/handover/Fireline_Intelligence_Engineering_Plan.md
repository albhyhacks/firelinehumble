# Fireline — Intelligence Engineering Plan

**Date:** 20 December 2026  
**Purpose:** Improve measurable wildfire forecasting and simulated decision quality for Ooty Hacks Mission 01: The Fireline.  
**Execution:** Local Codex, in the existing Fireline repository.

> Research prototype only. Outputs and crew coordination are for offline simulation, not operational firefighting, evacuation, or life-safety decisions.

## 1. Master prompt for Codex

Copy this prompt into local Codex after placing this Markdown file in the repository root (or give Codex its actual path).

```text
Act as my senior wildfire modeling, geospatial ML and scientific software engineering lead. Read Fireline_Intelligence_Engineering_Plan.md in full and follow its stage gates. Work in the existing repository, not a new project.

Our goal is to deliver a scientifically defensible, uncertainty-aware, adaptive wildfire forecasting system that generalizes to unseen fire events and regions and can compete using the organizers' actual scoring protocol. Do not assume their model, data or metric; verify the official problem statement.

First locate and inspect the source, model artifacts, dataset manifests, previous research audit, evaluation script, tests, execution paths and Git state. Treat the reported audit metrics as unverified hypotheses until reproduced. Preserve the original model, evidence and baseline. Record actual paths and commits; do not invent files or results.

Execute stages M0–M2 sequentially in this sprint. Do not advance past a failed or blocked gate, silently change scoring, tune on a final holdout or invent missing observations. Diagnose and fix confirmed defects; use small, reviewable changes, tests and reproducible evidence. If data access prevents a gate, report the exact blocker and work that is still justified without weakening the gate. Do not begin M3–M5 until the previous stage is qualified and I authorize the next sprint.

Prefer the simplest validated improvement: repair/calibrate the current stochastic spread engine before speculative deep learning. Separate ignition risk, active-fire spread and simulated crew optimization. Preserve the mandated grid, reporting interval, offline execution and existing UI/API compatibility if confirmed by the official brief; modify internal solver resolution if justified.

At every stage report commands, dataset/split hashes, errors, metrics, uncertainty, test counts, code diff and PASS/FAIL/BLOCKED evidence. Use the actual available CPU/GPU efficiently; avoid large downloads, external paid services or long GPU jobs without a justified experiment and my approval. No destructive edits, pushes or merges unless explicitly authorized. No real-world operational crew instructions.

Finish by producing a measured baseline-vs-candidate comparison and an explicit GO/NO-GO recommendation. Be skeptical of your own results: evidence is the definition of done, not the number of features or tests.
```

## 2. Independent critique and starting evidence

The local review claims 732 tracked files inspected structurally, 9,600 historical simulator runs and the following results. This plan's author has **not independently opened the project ZIP or rerun the experiments**. Codex must verify the claims, definitions, denominators, splits and original report; any discrepancy supersedes this summary.

| Reported evidence | What it does and does not establish | Priority |
|---|---|---|
| Ooty Extra Trees, 300 trees and 35 features; ROC AUC 0.833 | Discrimination on the reported evaluation, not 83.3% accuracy or proof of geographic transfer | P0 |
| Highest-risk 5% captures 37.3% of fires | Potential ranking lift of 7.46 over uniform selection, if coverage and event definitions are comparable | P1 |
| Average precision 0.097; 0.040 after shuffling fire history | 58.8% relative degradation; investigate past-only feature availability, prevalence, location memorization and leakage, not assume leakage is confirmed | P0 |
| Regional logistic ROC AUC 0.566 | Weak discrimination on that evaluation; not directly comparable with Ooty unless the populations, labels and splits match | P1 |
| Median simulated/observed fire area ratio 0.102 | Severe underprediction in the reported evaluation, not 10.2% accuracy. Duration, domain, observation, initialization and intervention matching must be checked before blaming the physics | P0 |
| 9,600 historical simulations | Distinct incident count, seeds, horizons and independence unknown; repeated runs are not independent observed fires | P0 |
| Synthetic burned-area reduction 22.6% | Possible simulator-specific benefit; cannot establish real-world effectiveness | P1 |
| Three demo scenarios: 100→39, 39→44, 5→5 ha | One improvement, one regression, one tie. Show all; don't cherry-pick | P1 |
| 24 Monte Carlo futures | Need convergence tests and independent evaluation of policy quality | P2 |
| 182/184 tests across batches | Wind-response and reproducibility failures reported; logs and test collection must be reconciled | P0 |

**Critique of the proposed V2:** a hybrid physics-plus-ML architecture is a candidate, not an inherently superior solution. Do not bolt a learned correction on a broken simulator. A 100 m grid with 600 s updates would cap axial spread at 0.167 m/s *if* the implementation permits only one adjacent cell transition per step. Trace the actual update rule to confirm or reject this hypothesis. The 64×64 grid covers 6.4×6.4 km (40.96 km²); check clipping for events larger than its domain. The official brief is authoritative if these working assumptions differ.

## 3. Architecture and definition of intelligence

Keep modules separate, with typed/versioned inputs and outputs:

```mermaid
flowchart TD
 A[Data contract and validation] --> B[Ignition risk model]
 A --> C[Observed active fire state]
 A --> D[Time-indexed environmental inputs]
 C --> E[Physical propagation engine]
 D --> E
 E --> F[Calibrated forecast ensemble]
 D --> F
 G[Optional learned correction after qualification] -.-> F
 F --> H[Independent evaluation]
 F --> I[Offline simulated policy planner]
 I --> H
 B --> H
 F --> J[Updated observation assimilation and reforecast]
 J --> C
```

Intelligence is measured by (1) accurate unseen forecasts, (2) sensitivity to actually available environmental changes, (3) calibrated uncertainty and failure awareness, (4) ability to assimilate new observations without retraining, (5) simulated decision robustness. Ignition probability and already-active fire spread are distinct targets. Do not use an ignition score as propagation probability without validating that relationship.

The baseline, calibration, and final evaluation must have separate data scopes. Preserve original artifacts and a feature flag/versioned configuration for any candidate. New API fields should be additive where possible.

## 4. Sequential execution plan

Each stage has one acceptance gate. Never mark PASS without saved evidence. Record FAIL when a tested claim fails and BLOCKED when required evidence is unavailable. A stronger metric alone cannot waive a critical invariant or integrity failure.

### M0 — Reproduce, inventory and establish a scientific contract (current sprint)

**Work**

- Record Git HEAD, status, dependency lockfiles, Python version, available CPU/RAM/GPU, deterministic seeds and all applicable project instructions. Do not reset or overwrite the user's work.
- Locate actual training, inference, dataset and simulation files; trace features → preprocessing → serialized model → risk output; active fire mask → environmental fields → transition rule → forecast; forecast → planner → simulation evaluator.
- Identify exact target definition, forecast issue time, prediction horizon, coordinates/CRS, grid dimensions, cell area, units, missing data conventions, output schema and official competition metric. If the organizer dataset/scoring protocol is unavailable, register provisional evaluation metrics and do not claim competition superiority.
- Reproduce the reported model metrics, simulated/observed area ratio, synthetic comparisons and test failures with unchanged baseline. Record label prevalence, unique incidents, number of repeats, locations, time range, event-level denominators, and measurement provenance. If historical evaluation uses final observed area but truncated simulations, diagnose and label that comparison invalid.
- Check download licenses and source manifests; do not manufacture organizer data or confuse synthetic simulations with measured events. Record whether existing reports have access to raw observations.
- Freeze a reproducible baseline (commit, model and dataset hashes, config, seeds, environments, raw per-event predictions and logs). Save a lightweight baseline script using repo conventions.

**Gate M0:** trace documented with source paths, baseline reproduction or explicitly reconciled difference, validated measurement contract, complete test collection and evidence bundle. If data is missing, gate is BLOCKED, not passed.

### M1 — Build the independent evaluation and data-integrity layer

**Work**

- Define event/group splits before training: disjoint fire IDs, spatially separated regions/blocks with appropriate buffers, and chronological past-to-future testing. Avoid overlap of the same incidents/neighboring cells across splits. Retain a locked final holdout; use train/validation only for tuning, and do not examine final-holdout labels until a candidate and protocol are frozen. A test set used for diagnosis becomes development data, not a final test.
- For every feature, assert timestamps/issue times ≤ forecast cutoff (future weather *forecasts* issued before cutoff are allowed; future observed weather is not). Build historical fire density, normalization, preprocessing and imputation from authorized training data and as-of historical records. Recompute features fold-wise. Verify future-label injection and overlapping event IDs are rejected.
- Audit historical activity with: historical-only, environmental-only, full, shuffled history, and no-history models under identical splits. Compare to simple climatology/spatial prior and logistic/tree baselines. Report prevalence and PR-AUC (average precision convention explicit), ROC AUC, Brier score, calibration curves and top-k recall/precision at useful coverage.
- Create matched spread evaluation: exact common initial observed state, valid time, duration, grid footprint, weather information available at issue, suppression assumptions, and burned/active mask definition. Treat unobserved, cloud-obscured or outside-domain cells as unknown, not automatically unburned. Do not convert FIRMS hotspots into exact 100 m perimeter truth. Evaluate at native reliable support where necessary.
- Add no-growth/persistence and simple physically motivated spread baselines. Report per event and lead time: newly burned and cumulative-area IoU/CSI (exclude or disclose initial mask effects), precision/recall, area MAE and signed/log area ratio with zero handling, growth direction/arrival-time errors only when supported by observations. Report sample counts and missingness. Aggregate by incident, with paired event-level bootstrap confidence intervals where sample counts support them; label unsupported estimates.
- Introduce a small deterministic fixture suite and evaluator integrity tests: exact match, no overlap, wrongly shifted map, no growth, unknown cells, zero-area handling, unequal horizon, split leakage and future timestamps.

**Gate M1:** evaluator rejects invalid and leaky fixtures, split manifests/hashes frozen, required baselines evaluated on development data, no leakage findings unresolved. Final holdout remains sealed. If adequate observations for spread are absent, mark spread qualification BLOCKED; risk and synthetic tests remain separately labeled.

### M2 — Diagnose and improve physical spread (current sprint's main task)

**Work**

1. Run the unchanged engine on matched historical development incidents and controlled fixtures with all suppression disabled for the pure propagation task where consistent with the observations; never silently compare suppressed and unsuppressed runs.
2. Isolate the area discrepancy via ablations: domain clipping, time horizon, initialization, neighbor update order, time/space conversion, wind direction convention, slope/aspect, fuel/moisture mappings, barriers, burning duration and transition probability. Check whether per-step probabilities incorrectly change with timestep; investigate the one-cell-per-step cap hypothesis.
3. Fix only confirmed defects and add regression tests. Use physically dimensioned rates (m/s) and consistent distance/time integration, including diagonal distances. If a cap is confirmed, consider substeps or an arrival-time solver while retaining the externally required reporting cadence. Test numerical convergence at representative discretizations; do not arbitrarily inflate spread to match area.
4. Calibrate a parsimonious, bounded rate-of-spread parameterization on TRAIN events; tune on VALIDATION events with the frozen evaluator. Favor combined spatial/temporal fit over final area alone. Document bounds, data provenance, fit objective and identifiability; output uncertainty if parameters are poorly constrained. Compare to unchanged engine and a simple spread baseline. Survey PROPAGATOR/FARSITE for ideas, not a claim that porting them guarantees accuracy.
5. Test deterministic seeded replay, isotropic calm/flat conditions, directional wind response including vector reversal and angle conventions, slope direction, fuel/moisture sensitivity within model assumptions, nonburnable barriers, edge clipping, energy/state invariants where applicable, and monotonic cumulative burned area. Fix both reported failing tests based on diagnosis; do not weaken assertions solely to obtain green.
6. Profile runtime, memory and numerical stability on 64×64 grids. Keep the offline workflow practical. Record median/p95 latency for reproducible benchmark conditions. Stop expensive tuning when development evidence plateaus.

**Gate M2:** both reported failures reproduced/reconciled and resolved where applicable; all required regression and integrity tests pass; matched VALIDATION events with event-level results show improvement in predeclared primary spread metric and area bias versus frozen baseline without a material regression in complementary metrics or runtime budget. Set material-regression thresholds and resource bounds before tuning, based on the brief and baseline. If improvement is uncertain, report NO-GO and retain baseline. Require positive evidence before candidate promotion; no promise of a fixed accuracy uplift. Freeze candidate/config and report, then stop for review. Do not spend the final holdout on iterative M2 development.

### M3 — Add adaptive temporal intelligence (next sprint; gated)

- Define time-indexed weather forecasts, fuel/moisture indicators and observation masks with units, timestamps and provenance. Issue forecasts using only information available at the time. Missing/expired inputs get a quality flag and conservative simulation fallback or explicit unavailable forecast; no fabricated values.
- Assimilate new active/burned observations into the valid state (preserve known history, uncertainty and observation quality) and reforecast from the observation time. Compare stale-input vs refreshed-input forecasts at equal cutoffs.
- Benchmark candidate spread model without ML correction, then a small bounded residual correction using available environmental features only if there are enough independent progression labels. Use a simple constrained regression/tree variant first. No requirement for a neural network. Enforce valid state/rate bounds and retain physics fallback for unknown environments.
- Add event-level uncertainty: sample justified variability in weather, fuel and parameters. Test ensemble size convergence (e.g., 24, 48, 96 using fixed paired seeds), calibrated burn probabilities and coverage, uncertainty vs forecast error, and detection/flagging of unfamiliar inputs.

**Gate M3:** dynamic forecasts and assimilation improve development metrics versus static alternatives or resolve a documented requirement without unacceptable regression; uncertainty calibration and OOD flag performance evidenced. Keep simpler version if correction doesn't help.

### M4 — Improve simulated decision intelligence (future sprint; gated)

- Make the planner consume calibrated forecast distributions rather than treating a single scenario as truth. Compare current policy, no intervention and existing simple dispatch baseline with identical simulated crew counts, capabilities, starting states, scenario distributions and resource constraints.
- Evaluate using disjoint random realizations and, where feasible, separate parameterized evaluation environments to reduce simulator overfitting. Same seeds across policies for paired comparisons; planning seeds cannot see evaluation futures. Record average and worst-tail simulated loss, spread reduction, feasibility violations, variability, compute budget and decision stability. Do not hardcode the showcased scenario IDs.
- Enforce simulated safety constraints independently of optimization, including rejection of infeasible simulated plans. No recommendations for actual crews; simulation-only output and UI disclaimers.

**Gate M4:** feasible decisions, no invariant violations, paired improvement on locked development scenarios or retain baseline; report regressions and worst cases. Synthetic performance never substitutes for empirical spread qualification.

### M5 — Locked competition-style evaluation and offline release (future sprint; gated)

- Freeze models, configuration, scoring, splits, preprocessing, random seeds and resource limits. Run the independent final holdout once and log all predictions, per-event metrics and uncertainty; report failure rather than repeatedly selecting on the holdout. If the test is reused for improvement, retire it and obtain a new independent set.
- Import organizer-provided data using its actual schema, rules and license; score using organizer metrics when published; maintain no-network operation during demonstration. Compare competitor performance only on identical data and rules if that evidence is available.
- Check end-to-end integration, fallback/error handling, deterministic replay, API/UI and offline reproducibility. Keep model version and data lineage visible. Package source/config, hashes, test/evaluation commands and evidence without secrets, restricted data or unnecessary binaries.

**Gate M5:** independently qualified forecasts with no integrity violations, verified offline integration and documented limits. No operational deployment claim. If final performance is not superior, say so and preserve evidence.

## 5. Evidence and reporting contract

Use existing repository conventions or create a clearly named, ignored-for-large-artifacts evidence directory; retain compact versioned summaries. At minimum, produce:

- `STATUS.md`: stage, gate status, verified change, remaining blockers, next action.
- `MODEL_MAP.md`: actual source paths, data flow, model parameters, assumptions.
- `EVAL_PROTOCOL.md`: target/time/space/metric definitions, comparators, fixed thresholds, input/label provenance, split policy, allowed availability.
- Baseline and candidate manifests: Git commit/dirty diff, dataset/model/config SHA-256, package/runtime versions, timestamps and seeds.
- Reproducible commands, full test logs, per-event/lead-time predictions/metrics (CSV or equivalent), aggregate metrics (JSON), plots and failed-case diagnostics; segregate synthetic, historical and unseen results.
- `EXPERIMENTS.md`: hypothesis, isolated change, command, data split, evidence, confidence and keep/revert decision. No cherry-picking.
- `MODEL_CARD.md` and concise final baseline-vs-candidate table, including known limitations and unsupported tasks. Mark fields UNKNOWN rather than fabricate.

Report after each gate: **Claim | Baseline | Candidate | Split/event count | Confidence/uncertainty | PASS/FAIL/BLOCKED | Evidence path**. Document test failures even when only test-environment related. Do not change evaluation criteria retrospectively. A test suite certifies implementation behavior under its inputs, not scientific accuracy.

## 6. Research references (methodological, not direct performance benchmarks)

- Trucchia et al. (2020), PROPAGATOR — stochastic cellular automata with physically based rate of spread: https://doi.org/10.3390/fire3030026
- Finney (1998), FARSITE — physical fire growth modeling and assumptions: https://research.fs.usda.gov/treesearch/4617
- Benali et al. (2023), PT-FireSprd — reconstructed progression/behavior of Portuguese fires; cannot directly establish Nilgiris accuracy: https://essd.copernicus.org/articles/15/3791/2023/
- Gerard et al. (2023), WildfireSpreadTS — 24-hour US remote-sensing sequences, not 10-minute local ground truth: https://zenodo.org/records/8006177
- NASA FIRMS — thermal anomaly resolution and limitations: https://firms.modaps.eosdis.nasa.gov/map2/
- Roberts et al. (2017), structured/blocked cross-validation: https://doi.org/10.1111/ecog.02881
- Saito & Rehmsmeier (2015), precision-recall evaluation for imbalanced classification: https://doi.org/10.1371/journal.pone.0118432

Use these to inform experiments. Verify access, licensing, units, data version and protocol compatibility before any import. Prioritize the mandatory organizer data and credible local measurements. Do not claim a source's published performance is directly comparable to Fireline on a different dataset or horizon.

**Immediate instruction:** complete M0, then M1, then M2 only when each prior gate passes. The goal of the sprint is a trustworthy, better-measured spread engine, not new features, a flashy demo, or an unverified accuracy target.
