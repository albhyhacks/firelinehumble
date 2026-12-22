"""Spread forecast learned from the organisers' own labelled transitions (core_reference/historical_transitions.csv).

The package's 12,120 transitions (120 historical scenarios) each say whether a burning cell lit one of its 8 neighbours in
the next 10-minute step, with the target's fuel density and moisture, the slope from source to target (degrees, uphill
positive), the wind towards the target (m/s) and the distance (100 m or 141.42 m). A logistic regression on those five
columns gives the chance per neighbour and step; its weights are a small JSON file (data/research/ps1_spread.json) and
forecasting needs numpy only (no numba, no pickle), so it also suits small devices.

Forecast: a seeded Monte Carlo of 3 and 6 steps from the estimated present state, with the wind held at the newest
readings that had arrived by the checkpoint (no later data). Assumptions, stated: cells on the edge of the estimated
burned area are taken as burning (start="perimeter"); a burning cell burns for the estimator's own burn-duration
estimate; cells already burning have a uniformly random time left.

Particle filter (track), which gives all four columns: fires grown from the known ignition with the learned chances and the
arrived wind, re-weighted at every step by the thermal readings made then (only packets that had arrived by the
checkpoint), then grown 3 and 6 steps more. A burning cell reads hot with chance HIT; any other cell with its source's
false-alarm rate, measured without truth where the fire cannot have reached yet.

    PYTHONPATH=. .venv/bin/python tools/ps1_spread.py [--particles 200]   # predictions_transitions.csv and _filter.csv
"""
import json
import sys
import time
import zipfile
from hashlib import sha256
from pathlib import Path

import numpy as np

N, CELL = 64, 100.0
ROOT = Path(__file__).resolve().parent.parent
WEIGHTS = ROOT / "data" / "research" / "ps1_spread.json"
FEATURES = ["fuel_density", "moisture", "slope_deg", "wind_toward_target_ms", "distance_m"]
STEPS = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0)]   # source -> target: dy north, dx east
RUNS = 200
HIT = 0.65      # chance a burning cell reads hot; from a development look at CAL01 (the brief allows CAL01 for development)


def fit(package):
    """Logistic regression on the labelled transitions only (no calibration truth). Saves and returns the weights."""
    import pandas as pd
    from sklearn.linear_model import LogisticRegression
    with zipfile.ZipFile(package) as z:
        h = pd.read_csv(z.open("core_reference/historical_transitions.csv"))
    x = h[FEATURES].astype(float)
    fill = x.median()
    x = x.fillna(fill)
    mean, scale = x.mean(), x.std()
    model = LogisticRegression(max_iter=1000).fit((x - mean) / scale, h["ignited_next_step"].astype(int))
    w = {"features": FEATURES, "fill": [round(float(v), 6) for v in fill], "mean": [round(float(v), 6) for v in mean],
         "scale": [round(float(v), 6) for v in scale], "coef": [round(float(v), 6) for v in model.coef_[0]],
         "intercept": round(float(model.intercept_[0]), 6), "rows": int(len(h)), "scenarios": int(h["scenario_id"].nunique()),
         "source": "core_reference/historical_transitions.csv"}
    WEIGHTS.write_text(json.dumps(w, indent=1) + "\n")
    return w


def weights():
    return json.loads(WEIGHTS.read_text())


def shift(a, dy, dx, fill=0.0):
    """out[..., y, x] = a[..., y - dy, x - dx]: for each target, the value at its source neighbour."""
    out = np.full(a.shape, fill, dtype=float)
    ys, yd = slice(max(dy, 0), N + min(dy, 0)), slice(max(-dy, 0), N + min(-dy, 0))
    xs, xd = slice(max(dx, 0), N + min(dx, 0)), slice(max(-dx, 0), N + min(-dx, 0))
    out[..., ys, xs] = a[..., yd, xd]
    return out


def chances(land, wx, w):
    """p[d, y, x]: chance that a burning neighbour in direction d lights cell (y, x) within one step."""
    elev = land["elevation"].astype(float)
    density, moisture = land["density"].astype(float), land["moisture"].astype(float)
    fill, mean, scale, coef = (np.array(w[k]) for k in ("fill", "mean", "scale", "coef"))
    p = np.zeros((len(STEPS), N, N))
    for i, (dy, dx) in enumerate(STEPS):
        dist = CELL * float(np.hypot(dy, dx))
        source = shift(elev, dy, dx, np.nan)
        slope = np.degrees(np.arctan((elev - source) / dist))
        wind = (wx["u"] * dx + wx["v"] * dy) / float(np.hypot(dy, dx))
        f = [density, moisture, slope, np.full((N, N), wind), np.full((N, N), dist)]
        z = w["intercept"] + sum(coef[j] * (np.where(np.isnan(f[j]), fill[j], f[j]) - mean[j]) / scale[j] for j in range(5))
        p[i] = np.where(np.isnan(source), 0.0, 1.0 / (1.0 + np.exp(-z)))
    return p * land["burnable"]


def forecast(burning, affected, land, wx, w, burn_steps, runs=RUNS, seed=0, start="perimeter"):
    """Chances of becoming newly affected within 3 and 6 steps (30 and 60 minutes)."""
    burnable = land["burnable"].astype(bool)
    p = chances(land, wx, w)
    lit = affected >= 0.5
    open_ = (~lit & burnable).astype(float)
    edge = lit & (sum(shift(open_, dy, dx) for dy, dx in STEPS) > 0)
    first = np.maximum(burning, affected * edge) if start == "perimeter" else burning
    first = np.clip(first, 0, 1) * burnable
    if not first.any():
        return np.zeros((N, N)), np.zeros((N, N))
    rng = np.random.default_rng(seed)
    last = max(int(round(burn_steps)), 1)
    on = rng.random((runs, N, N)) < first
    left = np.where(on, rng.integers(1, last + 1, size=(runs, N, N)), 0)
    done = np.broadcast_to(lit, (runs, N, N)) | on
    new = np.zeros((runs, N, N), dtype=bool)
    reached = {}
    for step in range(1, 7):
        safe = np.ones((runs, N, N))
        for i, (dy, dx) in enumerate(STEPS):
            safe *= 1.0 - p[i] * shift((left > 0).astype(float), dy, dx)
        light = (rng.random((runs, N, N)) >= safe) & ~done & burnable
        left = np.where(left > 0, left - 1, 0)
        left = np.where(light, last, left)
        done |= light
        new |= light
        if step in (3, 6):
            reached[step] = new.mean(axis=0)
    keep = (1 - affected) * burnable
    return reached[3] * keep, reached[6] * keep


def false_alarms(t, ignitions, hot):
    """Per source, the share of hot readings in cells the fire cannot have reached yet (at most one cell per step from the
    ignition). Truth-free. ignitions: {scenario: ignition cell} for the scenarios whose packets are used."""
    hits, seen = {}, {}
    for scenario, ignition in ignitions.items():
        d = t[t["scenario_id"] == scenario]
        iy, ix = divmod(ignition, N)
        y, x = np.divmod(d["cell"].to_numpy(), N)
        far = d[np.maximum(abs(y - iy), abs(x - ix)) > d["event_step"].to_numpy() + 1]
        by = (far["value"] >= hot).groupby(far["source_id"])
        for source, n in by.sum().items():
            hits[source] = hits.get(source, 0) + int(n)
        for source, n in by.count().items():
            seen[source] = seen.get(source, 0) + int(n)
    return {source: hits[source] / seen[source] for source in seen}


def winds(wthr, scenario, k):
    """Wind (towards east, towards north) for steps 0..k from the packets that had arrived by step k; gaps keep the last
    known value."""
    known = wthr[(wthr["scenario_id"] == scenario) & (wthr["available_step"] <= k) & (wthr["event_step"] <= k)]
    per = known.groupby("event_step")[["u", "v"]].median()
    return per.reindex(range(k + 1)).ffill().bfill().fillna(0.0).to_numpy()


def advance(left, lit, p, burnable, rng, now, last):
    """One 10-minute step for every particle: burning cells light neighbours, then burn down."""
    runs = left.shape[0]
    on = (left > 0).astype(float)
    safe = np.ones((runs, N, N))
    for i, (dy, dx) in enumerate(STEPS):
        safe *= 1.0 - p[i] * shift(on, dy, dx)
    light = (rng.random((runs, N, N)) >= safe) & (lit > now) & burnable
    left = np.where(left > 0, left - 1, 0)
    left = np.where(light, last, left)
    lit = np.where(light, now, lit)
    return left, lit


def track(t, wthr, land, w, scenario, k, ignition, burn_steps, false, hot, runs=2 * RUNS, seed=0, hit=HIT):
    """Particle filter: fires grown from the known ignition with the learned spread chances and the arrived wind, weighted
    at every step by the thermal readings made then (only packets that had arrived by step k), then grown 6 steps more.
    Returns chance burning, chance affected, and chances of becoming newly affected within 3 and 6 steps."""
    burnable = land["burnable"].astype(bool)
    rng = np.random.default_rng(seed)
    last = max(int(round(burn_steps)), 1)
    wind = winds(wthr, scenario, k)
    d = t[(t["scenario_id"] == scenario) & (t["available_step"] <= k) & (t["event_step"] <= k)]
    is_hot = d["value"].to_numpy() >= hot
    fa = d["source_id"].map(false).fillna(float(np.mean(list(false.values())))).to_numpy()
    gain = d["quality"].to_numpy() * np.where(is_hot, np.log(hit) - np.log(fa), np.log(1 - hit) - np.log(1 - fa))
    steps, cells = d["event_step"].to_numpy(), d["cell"].to_numpy()
    order = np.argsort(steps, kind="stable")
    bounds = np.searchsorted(steps[order], np.arange(k + 2))
    lit = np.full((runs, N, N), np.iinfo(np.int32).max, dtype=np.int32)
    left = np.zeros((runs, N, N), dtype=np.int32)
    y0, x0 = divmod(ignition, N)
    lit[:, y0, x0], left[:, y0, x0] = 0, last
    logw = np.zeros(runs)
    for s in range(k + 1):
        pick = order[bounds[s]:bounds[s + 1]]
        if len(pick):
            logw += (left.reshape(runs, -1)[:, cells[pick]] > 0) @ gain[pick]
            wts = np.exp(logw - logw.max())
            wts /= wts.sum()
            if 1.0 / np.sum(wts ** 2) < runs / 2:
                idx = np.minimum(np.searchsorted(np.cumsum(wts), (rng.random() + np.arange(runs)) / runs), runs - 1)
                left, lit, logw = left[idx], lit[idx], np.zeros(runs)
        if s < k:
            left, lit = advance(left, lit, chances(land, {"u": wind[s, 0], "v": wind[s, 1]}, w), burnable, rng, s + 1, last)
    wts = np.exp(logw - logw.max())
    wts /= wts.sum()
    # A share from `runs` fires is never reported as exactly 0 or 1: (count + 1/2) / (runs + 1), on burnable cells only.
    mean = lambda a: np.where(burnable, (np.tensordot(wts, a.astype(float), axes=1) * runs + 0.5) / (runs + 1), 0.0)
    burning, affected = mean(left > 0), mean(lit <= k)
    p = chances(land, {"u": wind[k, 0], "v": wind[k, 1]}, w)
    for s in range(k, k + 6):
        left, lit = advance(left, lit, p, burnable, rng, s + 1, last)
    return burning, affected, mean((lit > k) & (lit <= k + 3)), mean((lit > k) & (lit <= k + 6))


def main(package=None, runs=2 * RUNS):
    """Same cleaning and checkpoints as tools/ps1.py. Writes two new files only (the committed ones are not touched):
    predictions_transitions.csv (v3 state + learned forecast) and predictions_filter.csv (particle filter, all four).
    Fewer particles (--particles 200) run about 3x faster for small devices, slightly less accurate."""
    import pandas as pd
    sys.path.insert(0, str(ROOT))
    from tools import ps1
    package = Path(package or ps1.PACKAGE)
    w = weights() if WEIGHTS.exists() else fit(package)
    began, took, rows, rows_f = time.time(), [], [], []
    with zipfile.ZipFile(package) as z:
        land, t, wthr = ps1.terrain(z), ps1.thermal(z), ps1.weather(z)
        checkpoints = pd.read_csv(z.open("checkpoints.csv"))
        catalog = pd.read_csv(z.open("scenario_catalog.csv")).set_index("scenario_id")
    # The calibration scenario's packets when the package has it; otherwise every scenario's (a judge's own package).
    names = ["CAL01"] if "CAL01" in catalog.index else list(catalog.index)
    false = false_alarms(t, {s: int(catalog.loc[s, "initial_ignition_cell"][1:]) for s in names}, ps1.HOT)
    for r in checkpoints.itertuples():
        start = time.perf_counter()
        ignition = int(catalog.loc[r.scenario_id, "initial_ignition_cell"][1:])
        burning, affected, _, _, duration = ps1.estimator()(t, r.scenario_id, r.cutoff_step, ignition, land["burnable"])
        wx = ps1.weather_at(wthr, r.scenario_id, r.cutoff_step)
        new30, new60 = forecast(burning, affected, land, wx, w, duration, seed=r.cutoff_step)
        rows.append(ps1.table(r.scenario_id, r.cutoff_step, burning, affected, new30, new60, land["burnable"]))
        b, a, n3, n6 = track(t, wthr, land, w, r.scenario_id, r.cutoff_step, ignition, duration, false, ps1.HOT, runs=runs,
                             seed=r.cutoff_step)
        rows_f.append(ps1.table(r.scenario_id, r.cutoff_step, b, a, n3, n6, land["burnable"]))
        took.append(time.perf_counter() - start)
    report = {"weights": str(WEIGHTS.relative_to(ROOT)), "false_alarms": {k: round(v, 4) for k, v in false.items()}, "hit": HIT,
              "particles": runs}
    ps1.MADE.mkdir(parents=True, exist_ok=True)          # a fresh clone has no datasets/processed/ (gitignored)
    for name, parts in (("transitions", rows), ("filter", rows_f)):
        out = ps1.MADE / f"predictions_{name}.csv"
        pd.concat(parts).to_csv(out, index=False)
        report[name] = {"file": str(out.relative_to(ROOT)), "sha256": sha256(out.read_bytes()).hexdigest()}
    report.update(seconds_per_checkpoint_max=round(max(took), 2), seconds_total=round(time.time() - began, 1))
    print(json.dumps(report))


if __name__ == "__main__":
    args = sys.argv[1:]
    n = int(args[args.index("--particles") + 1]) if "--particles" in args else 2 * RUNS
    paths = [a for i, a in enumerate(args) if a != "--particles" and (i == 0 or args[i - 1] != "--particles")]
    main(*paths[:1], runs=n)
