"""Research forecaster around V0: inputs from a timestamped log, three tiers, stated uncertainty. Offline.

    PYTHONPATH=. datasets/raw/.venv/bin/python tools/forecaster.py evaluate     docs/tracks/PROTOCOL_P6.md, then saves the model

Not for firefighting or evacuation. Development fires only; the sealed fires are never read.
"""
import json
import pickle
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path

import numpy as np
from sklearn.isotonic import IsotonicRegression

from fireline.ingest import Log, Record, assess
from tools import progression as P

try:
    from tools import benchmark as B          # evaluation only; serving does not need its map libraries
except ImportError:
    B = None

OUT = P.ROOT / "docs" / "tracks" / "evidence" / "P6"
MODEL = P.ROOT / "datasets" / "processed" / "forecaster.pkl"
ZONE = timezone(timedelta(hours=1))             # Portuguese summer time, the clock of the maps
MAX_AGE_MIN = {"weather": 180, "perimeter": 1440}
HORIZONS = (1, 3, 6, 12)
DISC = [P.FEATURES.index(n) for n in ("log_d", "log_h")]     # benchmark.LINEAR["disc"]
NOTE = "Research replay. Not for firefighting, evacuation or life safety. Chances above 35% run too high."


def start_of(fire):
    zone = timezone(timedelta(hours=fire["utc_offset_h"])) if "utc_offset_h" in fire else ZONE
    return datetime.fromisoformat(fire["t0"][:16]).replace(tzinfo=zone)


def when(fire, minute):
    return (start_of(fire) + timedelta(minutes=float(minute))).isoformat()


def minute(fire, text):
    return (datetime.fromisoformat(text) - start_of(fire)).total_seconds() / 60


def weather_record(fire, t):
    """The newest archived hour at or before minute t, as a record that arrived at that hour."""
    hour = float(fire["wx_min"][np.searchsorted(fire["wx_min"], t, side="right") - 1])
    w = P.weather(fire, t)
    values = {"wind_speed_ms": float(np.hypot(w["u"], w["v"])), "wind_from_deg": float(np.degrees(np.arctan2(-w["u"], -w["v"])) % 360),
              "temp_c": w["temp"], "humidity_pct": w["humidity"], "gust_ms": w["gust"], "days_since_rain": w["days_since_rain"],
              "rain_30d_mm": w["rain_30d"]}
    return Record("weather", "ERA5 replay", when(fire, hour), when(fire, hour), 25000.0, "analysed", values)


def perimeter_record(fire, i):
    t = fire["times"][i]
    cells = np.argwhere(np.nan_to_num(fire["arrival"], nan=np.inf) <= t)
    return Record("perimeter", "PT-FireSprd replay", when(fire, t), when(fire, t), 100.0, "measured", {"cells": cells.tolist()})


def known_state(fire, perimeters, issue_min):
    """The state P.state would give, rebuilt from perimeter records alone."""
    times, arrival = [], np.full(fire["fuel"].shape, np.nan)
    for r in perimeters:        # oldest first; reports of one time count as one map
        t = minute(fire, r.observed_at)
        cells = tuple(np.array(r.values["cells"]).T)
        new = np.zeros(arrival.shape, bool)
        new[cells] = True
        arrival[new & np.isnan(arrival)] = t
        if not times or t > times[-1]:
            times.append(t)
    known = P.state({**fire, "arrival": arrival, "times": times}, len(times) - 1)
    return {**known, "t": issue_min, "map_t": times[-1]}


def chances(model, fire, known, h, wx):
    cells, far, near = P.candidates(fire, known, h)
    if not cells.any():
        return cells, np.zeros(0)
    x = P.features(fire, h, cells, far, near, known, wx)
    return cells, model(x.astype(np.float16))


class Forecaster:
    """`fire` gives the fixed layers (fuel, density, elevation, weather height, start of the record). Nothing else is read."""

    def __init__(self, models, envelope, spread):
        self.models, self.envelope, self.spread = models, envelope, spread

    def forecast(self, fire, log, issue_at, h):
        fixed = {k: fire[k] for k in ("fuel", "density", "elevation", "weather_height_m", "t0", "utc_offset_h") if k in fire}
        out = {"issued_at": issue_at, "horizon_h": h, "tier": "abstain", "reasons": [], "note": NOTE}
        latest, reasons = assess(log, issue_at, MAX_AGE_MIN, self.envelope)
        out["reasons"] = reasons
        if h not in HORIZONS:
            out["reasons"] = [*reasons, f"horizon must be one of {HORIZONS}"]
            return out, None, None
        if any(r.startswith(("no perimeter", "perimeter is", "burned area shrank")) for r in reasons):
            return out, None, None
        issue_min = minute(fixed, issue_at)
        perimeters = [r for r in log.as_of(issue_at) if r.kind == "perimeter" and minute(fixed, r.observed_at) <= issue_min]
        rows, cols = fixed["fuel"].shape
        if any(r >= rows or c >= cols for q in perimeters for r, c in q.values["cells"]):
            out["reasons"] = [*reasons, "a perimeter has cells outside the map"]
            return out, None, None
        known = known_state(fixed, perimeters, issue_min)
        weather = latest.get("weather")
        missing = [n for n in ("gust_ms", "days_since_rain", "rain_30d_mm") if weather and n not in weather.values]
        if missing:
            out["reasons"] = [*out["reasons"], "weather lacks " + ", ".join(missing)]
        tier = "distance only" if out["reasons"] else "V0"
        wx = {k: 0.0 for k in ("u", "v", "gust", "temp", "humidity", "days_since_rain", "rain_30d")}
        if tier == "V0":
            v = weather.values
            towards = np.radians(v["wind_from_deg"])
            wx = {"u": float(-v["wind_speed_ms"] * np.sin(towards)), "v": float(-v["wind_speed_ms"] * np.cos(towards)),
                  "gust": v["gust_ms"], "temp": v["temp_c"], "humidity": v["humidity_pct"],
                  "days_since_rain": v["days_since_rain"], "rain_30d": v["rain_30d_mm"]}
        cells, p = chances(self.models[tier], fixed, known, float(h), wx)
        if not len(p):
            out["reasons"] = [*out["reasons"], "no burnable land within reach"]
            return out, None, None
        expected = float(p.sum())
        out.update(tier=tier, expected_new_ha=round(expected, 1), burned_ha=int(known["burned"].sum()),
                   perimeter_age_min=round(issue_min - known["map_t"]),
                   weather_age_min=round(issue_min - minute(fixed, weather.observed_at)) if weather else None,
                   **describe(self.spread[tier], expected, int(h)))
        return out, cells, p


def fit_spread(expected, new):
    """From past cases: how far mapped new area falls from expected, and how often such a case grew at all."""
    ratio = np.log((new + 1) / (expected + 1))
    growth = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(np.log(expected + 1), new > 0)
    return {"low": float(np.quantile(ratio, 0.1)), "high": float(np.quantile(ratio, 0.9)), "growth": growth}


def describe(spread, expected, h):
    table = spread.get(h, spread["all"])
    low, high = (max((expected + 1) * np.exp(table[k]) - 1, 0.0) for k in ("low", "high"))
    out = {"new_ha_80": [round(float(low), 1), round(float(high), 1)],
           "chance_it_grows": round(float(table["growth"].predict([np.log(expected + 1)])[0]), 2)}
    if not spread["qualified"]:
        out["uncertainty"] = "not reliable: failed its coverage test"
    return out


def coverage(cases, held_out):
    """`held_out` yields (calibration cases, test cases). Cases are (horizon, expected, new)."""
    hit, brier, base = [], [], []
    for past, now in held_out:
        e, n = np.array([c[1] for c in past]), np.array([c[2] for c in past])
        by_h = {h: fit_spread(e[[c[0] == h for c in past]], n[[c[0] == h for c in past]]) for h in HORIZONS}
        for h, expected, new in now:
            t = by_h[h]
            low, high = (max((expected + 1) * np.exp(t[k]) - 1, 0.0) for k in ("low", "high"))
            hit.append((h, low - 0.5 <= new <= high))
            g = t["growth"].predict([np.log(expected + 1)])[0]
            brier.append((g - (new > 0)) ** 2)
            base.append((np.mean(n > 0) - (new > 0)) ** 2)
    return {"cases": len(hit), "covered": round(float(np.mean([v for _, v in hit])), 3),
            "by_horizon": {h: round(float(np.mean([v for k, v in hit if k == h])), 3) for h in HORIZONS},
            "growth_brier": round(float(np.mean(brier)), 4), "base_rate_brier": round(float(np.mean(base)), 4)}


def passes(c):
    return 0.72 <= c["covered"] <= 0.88 and min(c["by_horizon"].values()) >= 0.70 and c["growth_brier"] < c["base_rate_brier"]


def saved(name):
    return pickle.loads(next((B.CACHE / "F").glob("step_" + "?" * 12 + f"_{name}.pkl")).read_bytes())


def uncertainty(bench, tier):
    name = {"V0": "V0", "distance only": "disc"}[tier]
    case = lambda j, m: (int(bench.rows[j]["h"]), float(m["area"]), int(m["new"]))
    folds = saved(name)[0]
    cross = [([case(j, m) for j, m in folds.items() if bench.fold[bench.rows[j]["fire"]] != f],
              [case(j, m) for j, m in folds.items() if bench.fold[bench.rows[j]["fire"]] == f]) for f in range(B.FOLDS)]
    years = {y: {j: case(j, m) for j, m in saved(f"year{y}_{name}").items()} for y in range(2019, 2025)}
    forward = [([v for y, s in years.items() if y < now for v in s.values()], list(years[now].values())) for now in range(2020, 2025)]
    checks = {"cross_fold": coverage(folds, cross), "forward": coverage(folds, forward)}
    e, n = (np.array([case(j, m)[k] for j, m in folds.items()]) for k in (1, 2))
    h = np.array([bench.rows[j]["h"] for j in folds])
    spread = {int(k): fit_spread(e[h == k], n[h == k]) for k in HORIZONS}
    spread["all"] = fit_spread(e, n)
    spread["qualified"] = passes(checks["cross_fold"]) and passes(checks["forward"])
    return spread, {**checks, "qualified": spread["qualified"]}


def replay(bench, choices):
    """Each case through the log and the forecaster with its fold's model, plus the degraded inputs."""
    rows = {r["key"]: j for j, r in enumerate(bench.rows)}
    fires, scores = {}, {n: {} for n in ("current", "weather 6 h old", "weather 24 h old", "perimeter one map old")}
    worst, tiers, models = 0.0, {}, {}
    for f in range(B.FOLDS):
        test = {n for n in bench.fires if bench.fold[n] == f}
        pool = B.purge(bench.where, test, bench.fires, B.BUFFER_KM)
        models[f] = {"V0": bench.fit("trees", choices[f]["setting"], pool), "distance only": bench.fit("disc", None, pool)}
    for key, j in rows.items():
        name, i, h = key.split("__")
        i, h, f = int(i), int(h), bench.fold[name]
        fire = fires.setdefault(name, P.load(name))
        engine = Forecaster(models[f], {}, {t: {"qualified": False, "all": fit_spread(np.arange(1.0, 9), np.arange(8))} for t in models[f]})
        t = fire["times"][i]
        data, limit = bench.data[j], choices[f]["threshold"]
        records = [perimeter_record(fire, k) for k in range(i + 1)]
        for label, maps, age in (("current", records, 0), ("weather 6 h old", records, 360), ("weather 24 h old", records, 1440),
                                 ("perimeter one map old", records[:-1], 0)):
            if not maps:
                continue
            with tempfile.TemporaryDirectory() as d:
                log = Log(Path(d) / "log.jsonl")
                for r in (*maps, weather_record(fire, t - age)):
                    log.add(r)
                if age:      # stale weather is fed in as if current, to measure what staleness costs
                    stale = weather_record(fire, t - age)
                    log.records[-1] = Record(**{**stale.__dict__, "observed_at": when(fire, t), "available_at": when(fire, t)})
                out, cells, p = engine.forecast(fire, log, when(fire, t), h)
            if label == "current":
                tiers[out["tier"]] = tiers.get(out["tier"], 0) + 1
            if p is None:
                continue
            grid = np.zeros(cells.shape)
            grid[cells] = p
            q = grid[tuple(data["at"][data["judged"]].T)]
            if label == "current" and out["tier"] == "V0":
                worst = max(worst, float(np.abs(q - models[f]["V0"](data["x"])[data["judged"]]).max()))
            m = B.measure(q.astype(np.float32), data["y"], int(data["missed"]))
            scores[label][j] = {**m, "iou": float(m["iou"][list(B.THRESHOLDS).index(limit)])}
    return scores, worst, tiers


def evaluate():
    result = json.loads((P.ROOT / "docs" / "tracks" / "evidence" / "P3" / "results_F.json").read_text())
    choices = result["choices_by_fold"]["V0"]
    bench = B.Bench("F")
    spread, checks = {}, {}
    for tier in ("V0", "distance only"):
        spread[tier], checks[tier] = uncertainty(bench, tier)
    print(json.dumps(checks, indent=1), flush=True)
    scores, worst, tiers = replay(bench, choices)
    disc = saved("disc")[0]
    report = {"uncertainty": checks, "replay_tiers": tiers, "worst_difference_from_benchmark": worst, "updates": {}}
    now = scores["current"]
    for label, s in {**scores, "distance only": disc}.items():
        both = {j: s[j] for j in s if j in now}
        report["updates"][label] = {"cases": len(both), **{k: v for k, v in B.summary(bench, both, detail=False).items() if k in ("iou", "brier_skill")},
                                    "current_on_same_cases": {k: v for k, v in B.summary(bench, {j: now[j] for j in both}, detail=False).items() if k in ("iou", "brier_skill")}}

    whole = bench.fires
    setting = max((c["setting"] for c in choices), key=[c["setting"] for c in choices].count)
    models = {"V0": bench.fit("trees", setting, whole), "distance only": bench.fit("disc", None, whole)}
    wx = [weather_record(P.load(r["fire"]), P.load(r["fire"])["times"][int(r["key"].split("__")[1])]).values for r in bench.rows]
    envelope = {n: (float(min(w[n] for w in wx)), float(max(w[n] for w in wx))) for n in ("wind_speed_ms", "temp_c", "humidity_pct")}
    report["envelope"] = envelope
    # the fitted estimators, not the closures bench.fit returns
    fitted = {}
    for tier, made in models.items():
        fitted[tier] = next(c.cell_contents for c in made.__closure__ if hasattr(c.cell_contents, "predict_proba"))
    blob = pickle.dumps({"fitted": fitted, "used": setting["columns"], "envelope": envelope, "spread": spread})
    MODEL.write_bytes(blob)
    report["model_sha256"] = sha256(blob).hexdigest()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "model.sha256").write_text(report["model_sha256"] + "\n")
    (OUT / "results.json").write_text(json.dumps(report, indent=1))
    print(json.dumps({k: v for k, v in report.items() if k != "uncertainty"}, indent=1))


def load(path=MODEL, checksum=OUT / "model.sha256"):
    """The saved forecaster, or None when the file is missing or is not the one that was evaluated."""
    try:
        blob = Path(path).read_bytes()
        if sha256(blob).hexdigest() != Path(checksum).read_text().strip():
            return None
    except OSError:
        return None
    d = pickle.loads(blob)      # only after the checksum matched
    v0, disc, used = d["fitted"]["V0"], d["fitted"]["distance only"], d["used"]
    models = {"V0": lambda x: v0.predict_proba(x[:, :used].astype(np.float32))[:, 1],
              "distance only": lambda x: disc.predict_proba(x[:, DISC].astype(np.float32))[:, 1]}
    return Forecaster(models, d["envelope"], d["spread"])


if __name__ == "__main__":
    assert sys.argv[1:] == ["evaluate"], __doc__
    evaluate()
