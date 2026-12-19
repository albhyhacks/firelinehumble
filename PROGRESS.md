# Progress

Update after every task, not only after every module. Keep it under 120 lines.

## Now

- **Current module:** 1 - Fire world
- **Last finished task:** 1.4 Fire engine with hashed randomness
- **Next step:** 1.5 forecast from an observed fire
- **Tests:** 35 passed in 2.46s
- **How to run:** `uv venv .venv && uv pip install -r requirements.txt`, then `.venv/bin/pytest -q`

## Modules

| # | Module | Status | Result |
|---|---|---|---|
| 1 | Fire world | In progress | |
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

## Test seed log

Every use of seeds 1000 and above, with the reason.

| Date | Seeds | Config commit | Reason |
|---|---|---|---|

## Decisions

- Own fire engine. PROPAGATOR is only an outside check.
- Planner holds the current wind steady. An early 33-fire trial found no gain from planning over many winds.
- That trial: no action 304 ha, nearest unit 77 ha, planned line 60 ha on average. Made-up crew speeds, throwaway
  code, so treat it as a direction and not a result. Do not show it to judges.

## Blockers

- Waiting on organisers: definition of "contained"; whether open-source libraries and AI coding tools are allowed;
  data column names.

## Session log

One line per session: date, tasks done, what to do next.
