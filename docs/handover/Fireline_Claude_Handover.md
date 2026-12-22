# Fireline — Claude Engineering Handover

**Checkpoint:** 21 December 2026  
**Project:** Ooty Hacks Mission 01 — The Fireline  
**Goal:** Build a scientifically defensible, adaptive wildfire forecasting and offline simulated resource-coordination system that performs well on unfamiliar data.  
**Resume point:** Controlled physical calibration. First verify the existing evidence and lock a development evaluator. Do not start the project again.

> This is a research/simulation prototype. Do not use it for live firefighting, evacuation or life-safety decisions.

## 1. Instructions to Claude

You are the incoming senior engineering lead for Fireline. Continue the existing codebase, using this handover and the earlier `Fireline_Intelligence_Engineering_Plan.md` as engineering context. This handover supersedes the old plan's immediate start/stop instructions where they conflict; it does not waive scientific validation or official qualification requirements.

1. Read applicable repository instructions (including AGENTS.md/CLAUDE.md if present), this handover, the original engineering plan and the actual prior Codex evidence before editing anything.
2. Identify the repository root, current branch, HEAD, working-tree changes, baseline artifacts, scripts, reports and evidence paths. Use the user's existing checkout. Do not switch branches, reset, overwrite changes, push or merge without authorization.
3. Verify the frozen baseline and latest diagnostic receipts using their manifests, identity hashes and source locations. Treat the numbers below as previously **reported by local Codex**, not proof until corroborated by actual files. The handover author could not inspect the original ZIP; no evidence paths or Git HEAD have been invented.
4. Build a small checkpoint ledger mapping each module to the actual files, commands, evidence and gate result. Reuse verified results instead of repeating all 9,600 simulations. Rerun only a targeted check if existing receipts are missing, inconsistent or stale.
5. Execute the next modules sequentially. When a gate fails, stop dependent work. Independent software-reliability investigations may proceed without scientific data if clearly labeled. Never convert a missing-data blocker into a PASS.
6. Work with minimal dependencies, bounded experiments, reproducible seeds, resource limits and offline operation. No external paid APIs, secret disclosure or large downloads without approval. Use CPU first unless profiling justifies GPU.
7. Keep the original model, fixtures, evidence and baseline outputs immutable. Candidate changes must be reviewable, versioned and optional. No fabricated datasets, post-hoc metric changes, silent test weakening or competition-superiority claims.
8. For this handover sprint, work through H0, H1, H2 and H3 subject to their gates. Stop at the H3 review checkpoint, or sooner if blocked. H4–H7 describe subsequent work; await the owner's go-ahead before starting them.

**Core principle:** intelligence means forecasting better, adapting to available information, quantifying uncertainty and recognizing where predictions cannot be trusted. Do not add an LLM, neural network or UI feature just because it sounds advanced.

## 2. System overview

The prior local audit described approximately 732 tracked files in a hybrid system. Confirm the actual module names, dependencies and feature definitions in source.

| Component | Reported implementation | Responsibility |
|---|---|---|
| Fire risk prediction | Gradient Boosting / Extra Trees; Ooty model reportedly 300 trees, 35 inputs | Rank likelihood of fire occurrence; NOT the active fire propagation engine |
| Active fire prediction | Stochastic cellular automata/event-driven propagation | Predict fire state, spatial extent and arrival through landscape |
| Scenario forecasting | Monte Carlo, reportedly 24 futures per planning decision | Estimate conditional uncertainty and compare interventions in simulation |
| Resource planner | Pathfinding, assignment, strategy evaluation | Score simulated actions under resource constraints |
| Presentation/integration | Offline demonstration, existing app/API | Display versioned forecasts, cases and limitations |

Working specification from earlier planning: 64×64 cells, 100 m per cell, 10-minute external reporting interval. Verify this against actual code and official brief. The internal event queue is not restricted to one neighbor transition every ten minutes.

## 3. Work already completed — do not restart blindly

### M0: Baseline reproduction and inventory

Local Codex reported completion of baseline and inventory work. The original combined M0 gate is **BLOCKED**, not passed, because the official and historical measurement contracts are incomplete. Distinguish the internal baseline checkpoint from competition qualification.

| Evidence | Reported result | Correct interpretation |
|---|---|---|
| Ooty saved risk model | Average precision 0.0970; ROC AUC 0.8330; 244 detected events | Ranking performance under that evaluation; not 83.3% accuracy or proven transfer |
| Risk concentration | Highest-risk 5% captured 37.3% of fires | Useful prioritization if labels/denominators verified |
| Historical feature dependence | AP fell from 0.097 to 0.040 after shuffling fire history | Test leakage and geographic memorization; does not establish leakage |
| Regional logistic model | ROC AUC 0.566 in earlier audit | Weak reported evaluation; not directly comparable across different datasets |
| Historical spread replay | 48 incidents × 200 runs = 9,600 simulations; median predicted/observed NEW-area ratio 0.102 | Severe underprediction under stored replay inputs; 48 incidents, not 9,600 independent fires |
| Synthetic six-crew comparison | Mean saving 3.62 ha across 65 eligible fires | Simulation-only result; earlier audit also reported 22.6% synthetic reduction (verify denominator) |
| Demo examples | Traditional→Fireline: 100→39 ha (Fire 29), 39→44 ha (Fire 55), 5→5 ha (Ooty) | Mixed results; cannot claim consistent superiority |
| Tests | 184 collected; earlier batches 182/184 passing | Two known issues; do not claim full green |
| Integrity | Frozen config and historical result hashes still matched M0 at last checkpoint | Preserve and corroborate against current workspace |

The local agent reported saving a baseline manifest, model map, evaluation contract, status/gate evidence, and reproducible baseline scripts. Locate these in the project or its local audit/evidence directories. Do not invent exact filenames if they differ.

**Missing:** organizer data package, on-site scoring brief, confirmed issue-time rules, verified historical observation contract, fresh independent progression holdout. The public event website alone is not the scoring protocol. All 48 historical incidents have already been examined and are development data forever for this iteration.

### M2 diagnostic work: area underprediction (completed as investigation)

The first controlled diagnosis checked all 48 incidents:
- Mapped simulation duration matched follow-up time; initial fire masks matched; no observed fire map reached the grid boundary (under the stored mappings).
- Even with every permitted crossing succeeding, 4,630 of 5,846 observed newly burned burnable cells are unreachable within the mapped durations.
- Independent arrival-time solver matched the frozen engine's reachability maps cell-for-cell across all 48 incidents. This corroborates a computational bound under current rules, not the physical truth of those rules.

Latest decomposition:

| Source | Cells | Fraction of unreachable cells |
|---|---:|---:|
| Disconnected by modeled burnable-cell topology | 319 | 6.9% (all one incident) |
| Connected, earliest arrival too late | 4,311 | 93.1% |
| Total | 4,630 | 100% |

Thus 79.2% of the 5,846 observed new burnable cells were unreachable in this diagnostic; 1,216 were reachable. This is not a model accuracy score or a universal upper bound on area ratio (predictions may burn unobserved locations).

**Rejected or deprioritized hypotheses (for tested paths/inputs only):**
- No one-cell-per-ten-minute cap; event queue permits finer arrival timing. Do not reintroduce the old artificial-cap hypothesis as a confirmed bug.
- No tested factor-of-60, diagonal-distance or wind-direction implementation error.
- Removing wind worsened reachability; flattening elevation worsened spatial overlap.
- Sampling the same archived wind every minute altered the missed count by one cell; replacing individual moisture maps with their own means also changed the missed count by one cell. These probes do not establish that weather or moisture is physically unimportant.
- Grid clipping, initial mask and mapped-duration mismatch were not explanations in the tested incidents.
- A separate measurement issue: 49 observed burned pixels in seven incidents were classified nonburnable and excluded by the scorer. This tends to increase the reported area ratio by excluding observations from the denominator, all else equal; verify exact scorer semantics. Do not confuse these 49 with the 319 disconnected but modeled-burnable observed cells.

**Confirmed:** dominant constraint is crossing/arrival time under existing rate, fuel, terrain and weather inputs. **Unknown:** whether the underlying physical cause is fuel parameterization, inaccurate local weather, perimeter timing, unmodeled fire behavior, suppression history, or a combination. We have not established any particular physical correction as true. No model change has yet been made.

Reported evidence exists: root-cause report, ranked ablation findings, per-incident audit, topology decomposition, independent arrival-time solver, reproduction scripts, source references, manifests. Locate and inspect them.

### Software reliability findings (not closed)

1. **Demo replay:** fixture expects 43 ha; two fresh deterministic runs produced 39 ha. First decision difference near minute 240. Fixture provenance traced to commit `c49282e`, but no runtime/decision-score trace recorded. Original fixture untouched. Baseline and fixture are not interchangeable; do not overwrite expected values merely to pass.
2. **Wind response:** one failure 3.027 s vs 3 s; probe found planner scoring around 1.351–1.354 s, wind update around 1.525 s, and roughly 1.4 s additional request time beyond update/publication in later instrumentation. Concurrent playback holding a shared lock is the strongest explanation, not confirmed. Directly instrument lock wait, hold time, queueing and end-to-end latency before fixing.

## 4. Modular continuation roadmap

| Module | Maps to old plan | Starting status | Gate / dependency |
|---|---|---|---|
| H0 — Evidence reconciliation and checkpoint | M0 | READY | Corroborate receipts; freeze actual baseline identity |
| H1 — Development evaluator and data-integrity contract | M1 | PENDING | Valid fixtures, event grouping, declared metrics; distinguish historical replay vs prospective forecasting |
| H2 — Software reliability qualification | M2 support | PENDING | Direct timing evidence; deterministic replay/fixture provenance |
| H3 — Experimental physical calibration | M2 | NEXT MODEL WORK | H0 + H1 pass (development scope); bounded candidate test and review |
| H4 — Dynamic forecasts, risk integrity and uncertainty | M1/M3 | DEFERRED | H3 reviewed; sufficient time-indexed inputs |
| H5 — Hybrid learned correction (conditional) | M3 | DEFERRED | H4 qualified; adequate independent development labels |
| H6 — Simulated decision intelligence | M4 | DEFERRED | Credible forecast distribution; independent simulated policy evaluation |
| H7 — Independent release/organizer benchmark | M5 | BLOCKED | Fresh data + official contract + frozen version, no leakage |

### H0 — Evidence reconciliation and checkpoint

- Record actual Git HEAD/status, environment, CPU/RAM/GPU availability, original model and configuration identities, artifact checksums, local audit evidence locations, existing scripts and relevant instructions.
- Inventory the repository structurally using tracked files plus relevant untracked audit materials. Trace training/inference, spread/event queue, evaluation and planner code. Read all relevant docs/source; sample or hash numerical/binary artifacts instead of dumping them into context. Do not execute unknown third-party scripts blindly.
- Compare actual hashes with the M0 manifests; confirm latest diagnostic summary against raw per-incident records. Verify exact measurement denominators and source paths. Reuse evidence, run targeted checks where necessary. Note any missing/conflicting artifact and the exact recovery step.

**Gate H0:** internally corroborated baseline and latest diagnostic receipts, source/evidence map and reproducible entry points. If current files or hashes conflict, STOP to reconcile. Official competition qualification remains BLOCKED independently.

### H1 — Lock the development evaluation before calibration

- Distinguish archived-input historical replay (allowed for diagnosis, explicitly labeled) from prospective prediction (needs verified as-of inputs, issue times, labels and intervals). Establish exact mapped extent/CRS, mask alignment, observed new vs cumulative burned area, horizon, unknown pixels, suppression assumptions, source quality and 49 excluded pixels. Include mask-coverage sensitivity without silently rewriting the scorer. If mapped comparisons cannot be responsibly interpreted, block calibration and restrict work to fixtures.
- Freeze the 48 incidents as **development-only**, with group-disjoint event splits and spatial/temporal grouping where supported. Predeclare folds before experiments, retain an independent future holdout slot (currently unavailable), avoid neighboring or linked events crossing folds. Fit parameters only on training folds; evaluate untouched validation folds. Nested selection or clearly labeled fixed development protocol; never call these results a blind test.
- Establish one primary metric aligned to the target: per-incident newly burned IoU/CSI (define probability threshold or probabilistic score before experiments). Complement with area bias/MAE, precision, recall, reachability bound, coverage/exclusions and runtime p50/p95. Separate deterministic reachability from stochastic forecasts. Add proper probability scores/calibration when burn-probability targets justify them. Include matched frozen baseline and persistence/no-new-growth; choose a simple physically motivated comparator if feasible. Use paired event-level uncertainty estimates and show per-incident results.
- Test scorer fixtures: exact match, no overlap, shifted mask, unknown cells, zero observed growth, unequal horizon, disjoint IDs, transform/CRS mismatch and future-input rejection. Preserve original reported metric and clearly label any corrected evaluator. Freeze scoring code, split/config hashes, seeds, acceptance thresholds and compute budget BEFORE tuning.

**Gate H1:** development evaluator passes integrity fixtures, provenance/limitations documented, comparison contract and locked validation splits evidenced. If adequate matching cannot be established, H3 remains BLOCKED. Official metric and independent scientific qualification remain explicitly unverified.

### H2 — Close or precisely isolate reliability issues

- Instrument lock acquisition/wait/hold durations, concurrent playback, request phases, planner scoring, publication and serialization on current baseline. Run bounded repeats under comparable conditions; report p50/p95 and contention attribution. Fix only confirmed shared-state/lock issue with a regression test; verify state consistency, concurrent behavior and deterministic outputs. Do not relax the 3 s threshold to conceal a regression, and separate environment jitter from functional failure.
- Investigate fixture commit, prior dependency/runtime/seed/config, decision trace if reconstructable, and minute-240 divergence. Keep the 43 ha fixture intact as prior evidence. If provenance cannot be reconstructed, document it; a new versioned fixture may be proposed only with explicit approval and explain its intended contract and trace.
- Add tests for repeatable replay and concurrent weather update. Collect all tests and report exact pass/fail/skip counts, including known outstanding failures.

**Gate H2:** timing root cause measured; any fix has evidence and regression tests. Determinism documented; unresolved fixture discrepancy remains a named release blocker, not silently waived. The isolated H3 scientific experiment may continue if neither issue invalidates its data or reproducibility, but candidate promotion requires reliable relevant behavior.

### H3 — Experimental, versioned rate-of-spread calibration

This is the next meaningful model implementation task. No production model replacement.

1. Trace physical rate-of-spread functions, event-queue timing, land-cover/fuel mappings, units, wind/slope/moisture interactions and current bounds. Document explicit scientific assumptions and where local inputs are unverified. Compare principles to PROPAGATOR/FARSITE and source documentation already referenced in the original plan; verify cited sources and licensing if new data or code are used.
2. Estimate sensitivity/identifiability using the reachability solver and ranked diagnostics. Do not treat the 319 topologically disconnected pixels as fixable by increasing speed; examine the single incident's land-cover provenance separately. Preserve realistic barriers unless a data error is independently established.
3. Implement a small optional, versioned calibration configuration/module. Prefer a few interpretable, physically justified rate parameters or fuel-class factors. Establish bounds before experiments from source model and data; a global multiplier may be used as a diagnostic sensitivity only, not promoted without physical justification. Never use an observed final perimeter as an inference feature.
4. Compare candidate vs frozen baseline with same input, seeds, split, horizon, resources and scorer. Predeclare validation criteria: improvement in primary spread metric, reduction in bias and no material regressions in complementary metrics, runtime or invariants. Define practical margins and confidence criteria upfront; do not select retrospectively.
5. Cap search at **20 predeclared candidate configurations maximum across the sprint** (baseline/diagnostics tracked separately). Start with small seeded runs; promote only promising configurations to the predeclared full evaluation budget. Log wall time, simulation count and resource use. Set a hard run budget before execution based on observed runtime/owner constraints; stop if exhausted rather than silently expand it.
6. Verify physical invariants: reproducible seeded runs, nonburnable behavior, state conservation/monotonic cumulative burned area where applicable, finite rates, wind vector reversal, calm/flat fixture, slope/aspect, unit/diagonal consistency and event-order determinism. Check offline runtime, memory and API compatibility.
7. Produce event-level metrics, uncertainty, failed cases, fitted parameter values/bounds, sensitivity, code diff and reversible configuration. If no candidate meets predeclared criteria, retain baseline and report NO-GO plus next missing observation. If improvement exists, label it **development evidence only**, freeze the candidate for review and retain baseline as default.

**Gate H3:** bounded development comparison with valid H1 protocol and reproducible evidence; report GO for further independent validation or NO-GO. No assertion of physically verified Nilgiris performance without credible fresh progression data. Stop here and provide the owner a compact handoff with exact evidence paths and the next module.

### H4 — Adaptive temporal intelligence and risk-model integrity (later)

- Verify forecast issue-time and feature availability; ensure past-only historical fire activity, fold-specific preprocessing, proper spatial/time splits and no future labels. Compare history-only, environment-only, full and shuffled/without-history models; report prevalence, AP, ROC AUC, calibration and top-k recall.
- Support timestamped forecasts and observation assimilation; preserve known cumulative burn state, quality masks and future cutoffs; test refresh vs stale-input at matched issue times. Flag missing, stale and out-of-domain input; avoid invented weather.
- Quantify uncertainty via justified ensemble variability and convergence (24/48/96 as candidate study sizes, not mandated). Test probability calibration, coverage, error and uncertainty. Keep 10-minute external reporting if required.

**Gate H4:** verified availability rules and nonleaky development evaluation, measured improvement or justified requirement, uncertainty/quality diagnostics. No unsupported 10-minute ground truth fabricated from sparse satellites.

### H5 — Conditional learned corrections (later)

- Add bounded learned residual corrections only if H3/H4 yield viable baseline and sufficient independent development progression labels; start simple, e.g. constrained regression/tree. Compare against physical-only model using the same protocol. Constrain rates/state and fallback on unknown regions.
- Do not proceed with deep learning simply for novelty. A simpler model wins if equal or better on predeclared results.

**Gate H5:** measurable, reproducible incremental benefit, no leakage, physical invariants and acceptable uncertainty; otherwise reject correction.

### H6 — Simulated planning optimization (later)

- Evaluate current, simple dispatch and alternative policies with equal simulated resources, constraints and initial conditions. Separate planning random seeds from evaluation seeds; pair evaluation scenarios across policies; include independent parameterized simulation environments when feasible, tail loss, feasibility, variance and runtime.
- Use verified simulated constraints independent of planner; no direct live crew guidance. Synthetic savings do not establish real-world benefits.

**Gate H6:** robust simulated improvement or preserve old policy, no violations, worst-case evidence and transparent limits.

### H7 — Blind evaluation, official data and release (later)

- Obtain official on-site brief and data legitimately; record schema, license, forecast targets, issue-time rules, scoring, hardware/runtime and offline requirements. Acquire a genuinely fresh independent progression dataset with compatible observations; do not reuse the 48 examined fires.
- Freeze model/code/config, split, scoring, resource limits and input eligibility. One locked evaluation; if test informs redesign, retire it and get another independent test. Compare organizer model only if identical-input and scoring evidence is available.
- Verify integration, offline operation, reproducibility, API contract, error states, evidence package and user-facing research/simulation limits.

**Gate H7:** independent validation and official protocol verified; otherwise mark BLOCKED or NO-GO. Do not claim superiority based on unmatched datasets, synthetic outcomes, AUC or test counts.

## 5. Mandatory evidence and progress format

Use existing evidence conventions; discover actual locations, and establish a single authoritative status file. Update at module boundaries, retaining prior entries and paths rather than overwriting history. At minimum:

- `STATUS.md` or existing equivalent: module ID, status (PASS/FAIL/BLOCKED/NOT STARTED), scope, exact evidence, remaining dependencies, next action.
- Model map, evaluation protocol, baseline/candidate manifests (SHA-256 of artifacts/config/data/splits, Git identity/diff, dependency/runtime versions, seeds/commands).
- Complete per-event results, fold and scenario IDs, metrics JSON/CSV, aggregate uncertainty, test logs and failure cases. Label historical replay, synthetic, internal validation and independent test results separately.
- Experiment ledger: hypothesis, controlled change, budget, parameter bounds, result, evidence path, keep/reject decision.
- Reliable local one-command reproduction where practical; no credentials or restricted datasets copied into reports.

At each gate answer:
`Module | Claim | Frozen baseline | Candidate | Split/event count | Uncertainty | PASS/FAIL/BLOCKED | Evidence path`

At final checkpoint provide:
1. Exact modules completed and blockers.
2. Code/files changed; what remained immutable.
3. Reproduction commands and full test counts.
4. Baseline-vs-candidate table, failed cases, resource usage and limitations.
5. GO/NO-GO; next module and why.
6. A short operator-readable resumption instruction for another agent.

## 6. Research references and cautions

- PROPAGATOR: https://doi.org/10.3390/fire3030026 — stochastic CA and rate-of-spread modeling.
- USDA FARSITE: https://research.fs.usda.gov/treesearch/4617 — physical fire growth models/assumptions.
- PT-FireSprd: https://essd.copernicus.org/articles/15/3791/2023/ — observed Portuguese progression, not local Nilgiris ground truth.
- WildfireSpreadTS: https://zenodo.org/records/8006177 — daily US sequences; not ten-minute local ground truth.
- NASA FIRMS: https://firms.modaps.eosdis.nasa.gov/map2/ — active-fire thermal anomalies are not exact burn perimeters; respect native resolution and missing detections.
- Structured cross-validation: https://doi.org/10.1111/ecog.02881
- PR vs ROC under imbalance: https://doi.org/10.1371/journal.pone.0118432

Recheck applicability, data licensing and provenance before relying on these references. The organizer requirements and real performance of their model are unknown.

## 7. One-line launch instruction for the owner

Open Claude in the current Fireline repository, place this file and the original engineering plan in the accessible workspace, and say:

> Read Fireline_Claude_Handover.md completely, reconcile it with the actual repository and prior Codex evidence, and resume modular work from H0. Verify existing results rather than restarting from scratch. Execute H0–H3 only under the stated gates, preserve the baseline, and stop for review with reproducible evidence and the next module.
