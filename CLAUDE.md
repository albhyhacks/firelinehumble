# Fireline

Offline wildfire simulation and decision tool for Ooty Hacks 2026, Mission 01.
Pitch: "Fireline knows when to fight the fire and when to fall back."

It simulates a fire on a 64 x 64 grid, tests direct attack against falling back to cut a line,
picks the better one, explains why, and proves it beats simple dispatch on unseen fires.

## Every session

1. Read `PROGRESS.md`, then only the current module in `PLAN.md`.
2. Run `pytest -q`. If something is broken, fix that first.
3. Continue from the first unchecked task. Do not start later modules.
4. After EACH task: run its tests, tick it in `PROGRESS.md`, update "Next step", commit.
   The session can end without warning, so never leave `PROGRESS.md` out of date.
5. When a module's "Done when" list passes: fill in its results, commit, stop, and report in
   5 lines or fewer: what works, how to run it, results, problems, next module.

## Rules that must never break

- **The planner cannot see the future.** It gets the observed fire, current wind and unit status.
  It never gets the true future wind, the world seed or true hidden fuel speeds.
- **One owner of state.** Only `world.py` changes the fire or the units.
- **Same fire for every tactic.** Randomness is a hash of (seed, cell, neighbour), never a
  running random generator inside the engine.
- **No invented results.** Every number shown comes from a saved run. Report losses too.
- **Do not tune on test fires.** Seeds 0-99 are for development. Seeds 1000-1099 are for the final test.
  Log every use of the test seeds in `PROGRESS.md`.
- **Label the data.** Every layer is `organiser`, `observed`, `modelled` or `synthetic`.
- **Offline.** No network calls, CDN links or web fonts at runtime.

## Conventions

- Arrays are `[row, col]`. Row 0 is north. Cells are 100 m. 64 x 64 cells.
- Time is minutes from the start. The decision step is 10 minutes.
- Wind is stored as `u` (towards east) and `v` (towards north) in m/s.
  Input wind directions are "from", clockwise from north: `u = -s*sin(d)`, `v = -s*cos(d)`.
- Elevation in metres, slope in degrees, moisture as a fraction 0-1, speed in m/min, area in hectares.
- All tunable values live in `config.yaml`. No magic numbers in code.

## Stack

Python 3.11+, NumPy, Numba, SciPy, pandas, scikit-learn, FastAPI, pytest.
Frontend: one page of plain HTML, JavaScript and canvas. No build step before Module 6.
Ask before adding any other dependency.

## Layout

```
fireline/   snapshot.py engine.py world.py units.py planner.py policies.py
            experiment.py importer.py ai.py server.py
web/        index.html app.js style.css
data/       maps, import settings          runs/   saved results
tests/      one file per module            config.yaml
```

## Working style

- Simplest thing that passes the module's checks. No extra features, layers or abstractions.
- Write the tests listed in `PLAN.md` first, then the code.
- If a task fails twice, write the problem under "Blockers", try the simpler option, and move on.
- If a gate fails, report it. Never change the test to make it pass.
- Write the engine from the formulas in `PLAN.md`. Do not copy code from PROPAGATOR or other repos.
- Keep replies short. Do not print whole files.

## Git

- Commit locally after each task with a short message.
- Never push. The user pushes.
- Never add Claude as co-author or mention Claude in commits.
