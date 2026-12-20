# The damp fuel trial (PLAN.md, 7.6)

A trial, not part of the app. Take `physics` commit 0c1f1fb, apply `engine.patch`, copy `run.py` and `tools/score_real_fires.py`
into its `tools/` and `data/real_fires/tune` into its `data/real_fires/`. Then `python tools/run.py grid.json 200` and
`python choose.py grid.json result.json`. That gives `runs/real_tune_damp_2.json`. The patch changes `_spread` only, so the
planner does not run with it.
