"""Tiers and the no-future rule of tools/forecaster.py, on a made-up fire. Research environment (needs rasterio)."""
import numpy as np
import pytest

pytest.importorskip("rasterio")

from fireline.ingest import Log, Record                   # noqa: E402
from tools import forecaster as F                          # noqa: E402

N = 60


def fire():
    arrival = np.full((N, N), np.inf)
    arrival[28:32, 28:32] = 0
    arrival[28:32, 32:36] = 120
    return {"fuel": np.ones((N, N), np.int64), "density": np.full((N, N), 0.5), "elevation": np.zeros((N, N)),
            "weather_height_m": 0.0, "t0": "2020-08-01 12:00", "arrival": arrival, "times": [0.0, 120.0]}


def weather(f, at, arrived=None, **change):
    values = {"wind_speed_ms": 3.0, "wind_from_deg": 270.0, "temp_c": 30.0, "humidity_pct": 30.0, "gust_ms": 6.0,
              "days_since_rain": 20.0, "rain_30d_mm": 1.0, **change}
    return Record("weather", "test", F.when(f, at), F.when(f, arrived if arrived is not None else at), 1000.0, "measured",
                  {k: v for k, v in values.items() if v is not None})


def engine():
    spread = {"qualified": False, "all": F.fit_spread(np.arange(1.0, 9), np.arange(8))}
    return F.Forecaster({"V0": lambda x: np.full(len(x), 0.2), "distance only": lambda x: np.full(len(x), 0.1)},
                        {"wind_speed_ms": (0, 15)}, {"V0": spread, "distance only": spread})


def run(tmp_path, records, at=130, h=3):
    log = Log(tmp_path / f"log{len(list(tmp_path.iterdir()))}.jsonl")
    for r in records:
        log.add(r)
    return engine().forecast(fire(), log, F.when(fire(), at), h)


def test_tiers(tmp_path):
    f = fire()
    maps = [F.perimeter_record(f, 0), F.perimeter_record(f, 1)]
    assert run(tmp_path, [*maps, weather(f, 120)])[0]["tier"] == "V0"
    assert run(tmp_path, maps)[0]["tier"] == "distance only"
    assert run(tmp_path, [*maps, weather(f, -120)])[0]["tier"] == "distance only"
    assert run(tmp_path, [*maps, weather(f, 120, wind_speed_ms=40.0)])[0]["tier"] == "distance only"
    assert run(tmp_path, [*maps, weather(f, 120, gust_ms=None)])[0]["tier"] == "distance only"
    assert run(tmp_path, [weather(f, 120)])[0]["tier"] == "abstain"
    assert run(tmp_path, [*maps, weather(f, 1700)], at=1700)[0]["tier"] == "abstain"
    shrunk = Record("perimeter", "bad", F.when(f, 125), F.when(f, 125), 100.0, "measured", {"cells": [[28, 28]]})
    assert run(tmp_path, [*maps, shrunk, weather(f, 120)])[0]["tier"] == "abstain"
    assert run(tmp_path, [*maps, weather(f, 120)], h=2)[0]["tier"] == "abstain"


def test_a_record_that_has_not_arrived_changes_nothing(tmp_path):
    f = fire()
    before = [F.perimeter_record(f, 0), weather(f, 30)]
    later = [F.perimeter_record(f, 1), weather(f, 60, arrived=200, wind_speed_ms=14.0)]
    a, _, p = run(tmp_path, before, at=60)
    b, _, q = run(tmp_path, [*before, *later], at=60)
    assert a == b and np.array_equal(p, q)
    assert a["burned_ha"] == 16 and a["uncertainty"].startswith("not reliable")


def test_model_file_must_match_its_checksum(tmp_path):
    (tmp_path / "m.pkl").write_bytes(b"not the evaluated model")
    (tmp_path / "m.sha256").write_text("0" * 64)
    assert F.load(tmp_path / "m.pkl", tmp_path / "m.sha256") is None
    assert F.load(tmp_path / "absent", tmp_path / "m.sha256") is None


def test_cells_off_the_map_and_two_reports_of_one_time(tmp_path):
    f = fire()
    maps = [F.perimeter_record(f, 0), F.perimeter_record(f, 1)]
    off = Record("perimeter", "bad", F.when(f, 125), F.when(f, 125), 100.0, "measured",
                 {"cells": maps[1].values["cells"] + [[N, 3]]})
    out, _, p = run(tmp_path, [*maps, off, weather(f, 120)])
    assert out["tier"] == "abstain" and p is None and "outside the map" in out["reasons"][-1]
    once = run(tmp_path, [*maps, weather(f, 120)])[2]
    twice = run(tmp_path, [*maps, maps[1], weather(f, 120)])[2]
    assert np.array_equal(once, twice)
