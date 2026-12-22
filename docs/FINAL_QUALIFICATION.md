# Final qualification (22 Dec 2026, evening)

No further model experiments. Preserved: every model file, protocol and evidence file. Status of the research models, all **simulated evidence only**:

| Model | State | Reason |
|---|---|---|
| Frozen release `fireline-frozen` (c91f303) and v4 (`tools/fire_state.py`) | unchanged, v4 experimental | simulated-only qualification (`docs/tracks/REPORT.md`) |
| v5 (`tools/arrival.py`), v5.1 (`arrival51.py`) | experimental, not qualified | v5: fails barrier false alarms, time, inverted source (`docs/v5/M2_RESULTS.md`); v5.1: no gain over v5 (`V51_RESULTS.md`) |
| **v5.2** (`tools/arrival52.py`) | **strongest experimental state estimator**, not qualified | passes 10 of 12 gates; fails original barrier gate 5 and the 20 s time gate (36.7 s) (`V52_RESULTS.md`) |
| **v5.3** (`tools/arrival53.py`) | **faster alternative**, not qualified | passes time (18.1 s), the approved barrier-specific gate B1 and the rest; fails gate 13 (affected IoU against v5.2, lower end -0.038 against an allowance of -0.03) and original gate 5 (`V53_RESULTS.md`) |

- **Barrier metric.** The barrier-specific measure (false alarms near barriers minus false alarms elsewhere, "barrier excess") is accepted as the
  measure of barrier handling, as approved. The **original gate 5 failure stays on record** for v5, v5.1, v5.2 (0.089 against 0.040) and v5.3 (0.062 against 0.040):
  that gate compares with v4, which flags few cells everywhere, so it does not isolate barriers. It was not relaxed and nothing was promoted on the swap alone.
- **Gate 13 is not relaxed.** v5.3 is not promoted.
- **Nothing is integrated** into the engine, planner, demo or research page. The default behaviour is the frozen release.

## v5.3 reproducibility caveat
`tools/arrival53.py` starts a second estimator run only if the first took **under 6 s of wall-clock time** (`SECOND_RUN_BELOW_S`). The same readings can therefore give
different output on a slower or busier machine (one run) and a faster one (best of two by fit). Within one machine and a quiet load it is repeatable (fixed seeds), but it is
**not guaranteed bit-for-bit reproducible across machines**. The reported tests ran under varying load (up to 8 parallel workers), so some checkpoints took one run and some two. v5.2 always runs twice and is deterministic given the seeds.
A deterministic variant (always one run, or a fixed rule on the size of the problem rather than elapsed time) would need a new protocol and fresh seeds.

## Regression and the failed performance test
- Full suite on the final code (22 Dec 20:10): 263 passed, 3 skipped, 1 failed: `tests/test_engine.py::test_speed_gate_3500_fires_under_2_seconds[storm]`.
- Rerun alone on a quiet machine (load about 1.8, mostly desktop and unrelated background processes) six times: **it fails every time**, 2.16 to 2.58 s against the 2 s gate;
  the `maps` case of the same test takes 0.19-0.21 s. The documented figures from 19-20 Dec on the original machine state were 0.07 s (maps) and 0.79 s (storm): the same code now takes about 2.9 times as long on both cases.
  The CPU governor was `powersave` with cores reported at 0.7-1.5 GHz. This points to the machine's power state, not the code (`fireline/engine.py` is unchanged since 20 Dec; no v5 change touches it), but **I could not change the governor and have not shown that it is the cause**. The gate and the test are unchanged; the failure stands as an open, environment-dependent item.
- v5.x modules and tests: `tests/test_arrival*.py` (6 + 4 + 5 + 4 = 19 tests) pass.

## Offline operation
Network refused by a socket guard (`sitecustomize` that blocks every connection that is not to the local machine; an outside URL raised `URLError`): the server started, `tools/check_demo.py` exit 0
(demo, approval, results, research replay, fallback, abstention, imported map, experimental comparison), and the research and v5.x test files passed (31 tests). No part of `fireline/` or `web/` loads an outside resource.
A kernel network namespace (`unshare -n`) was not permitted on this machine, so the guard works inside Python only.

## Clean-clone check (branch `visshal`, final commit before push)
A fresh `git clone` of the branch into an empty folder, run with the app environment and the network guard above: `tools/check_demo.py` exit 0; full suite **263 passed, 4 skipped, 0 failed** (5 min 37 s).
**The speed gate passed in this run** (the machine was under sustained load from the suite itself), while the same test fails on its own on this machine (above): the result depends on the machine's CPU state, which supports the environment explanation without proving it.
The four skips: three need `rasterio` (the research environment); one (`tests/test_research.py:74`) needs `data/ignition_research.joblib`, which is **not in git** (gitignored with `data/ignition_region_asof.joblib`; large, rebuilt offline from the tracked tables by `PYTHONPATH=. python tools/p9.py`). Nothing else required for the demo, the tests or research mode was missing from the clone.
