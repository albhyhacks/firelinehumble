# Progress

Update after every task, not only after every module. Keep it under 120 lines.

## Now

- **Current module:** 2 - Crews and fair testing (not started)
- **Last finished task:** 2.1 Crew movement, cutting and rest
- **Next step:** 2.2 world loop, observation and log
- **Tests:** 50 passed in 4.17s
- **How to run:** `uv venv .venv && uv pip install -r requirements.txt`, then `.venv/bin/pytest -q`

## Modules

| # | Module | Status | Result |
|---|---|---|---|
| 1 | Fire world | Done | All checks pass; 3,500 fires in 0.07 s (maps), 0.79 s (20 m/s storm) |
| 2 | Crews and fair testing | Not started | |
| 3 | Planner | Not started | Gate: pending |
| 4 | Demo screen | Not started | |
| 5 | Data and AI | Not started | Gate (self-correction): pending |
| 6 | Win the room | Not started | |

Status is one of: Not started, In progress, Done, Cut.
Tick individual tasks in `PLAN.md`.

## Results

Only numbers from saved runs. Give the file in `runs/`.

| Date | Module | Test | Seeds | Result | File |
|---|---|---|---|---|---|
| 2026-12-19 | 1 | 3,500 six-hour fires, gate < 2 s | maps 0-34, fires 0-99 | 0.07 s; storm 0.79 s | runs/module1_tests.txt |
| 2026-12-19 | 1 | Unfought fire size, 12 h | maps 0-99, fires 0-34 | mean 38 ha, median 12 ha; 40% stay at 5 ha or less | runs/module1_fire_sizes.txt |

## Test seed log

Every use of seeds 1000 and above, with the reason.

| Date | Seeds | Config commit | Reason |
|---|---|---|---|

## Decisions

- Own fire engine. PROPAGATOR is only an outside check.
- Planner holds the current wind steady. An early 33-fire trial found no gain from planning over many winds.
- That trial: no action 304 ha, nearest unit 77 ha, planned line 60 ha on average. Made-up crew speeds, throwaway
  code, so treat it as a direction and not a result. Do not show it to judges.
- `ootyhack` is its own git repo, because the parent repo is the whole home folder.
- PyYAML added: `config.yaml` needs a parser. PNGs are written with the standard library.
- Extra files: `synthetic.py` (map generator) and `preview.py`.
- Many synthetic fires die out alone. Module 2 must use the same fires for every tactic and report small ones too.
- Wind and fuel are read when the source cell ignites, as in the plan. A later wind shift does not alter a crossing
  already under way, and burn time does not limit spread.

## Blockers

- Waiting on organisers: definition of "contained"; whether open-source libraries and AI coding tools are allowed;
  data column names.

## Session log

One line per session: date, tasks done, what to do next.

- 2026-12-19: Module 1 done (1.1-1.6). Next: Module 2.
