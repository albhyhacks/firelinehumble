# Intelligence sprint status

**Current gate M0 — BLOCKED. M1 and M2 have not started.** Baseline source and model artifacts are preserved. No candidate has been promoted. The official organizer data, scoring specification and validated forecast issue-time contract are absent. Raw per-cell historical predictions and a fresh independent final holdout are also absent. A prior final holdout of 48 Portuguese events has already been examined, so it cannot serve as a fresh final holdout.

| Claim | Baseline | Candidate | Events/split | Confidence | Gate | Evidence |
|---|---:|---|---|---|---|---|
| Ooty detection ranking AP | 0.0970, AUC 0.8330 | None | 244 detections, 16,244 sampled rows, 2024–25 | Sampled-background ranking only | Reproduced | `baseline_manifest.json`, `capture.log` |
| Historical spread size | Median ratio 0.102, IoU 0.042 mean | None | 48 incidents, 200 runs each | Observation matching unverified | Provisional | `saved_summary.json`, `../../runs/real_final_reference.json` |
| Synthetic dispatch | 16.03 vs 12.42 ha | None | 65 paired fires | Simulation only | Reproduced from CSV | `saved_summary.json` |
| Full test collection | 184 | None | Project suite | One demo mismatch, wind timing issue documented | Collected | `test_collection.log`, `demo_test.log` |
| Official competition metric | UNKNOWN | None | Organizer data unavailable | None | BLOCKED | `../../datasets/common/organizer_datasets.md` |

Next action requires the official brief, scoring protocol, organizer data manifest and issue-time semantics, plus a new independent event holdout. After M0 measurement terms are confirmed, run M1's split and evaluator gates before changing spread physics. No speculative rate inflation or holdout tuning is justified.

The public [OOTY HACKS page](https://ootyhacks.hackhere.in/) confirms the mission theme but does not publish the complete evaluation brief. Supplying the on-site brief and organizer package is the concrete dependency to clear this gate.
