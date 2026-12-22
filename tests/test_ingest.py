"""Failure injection for the observation log: late, stale, missing, broken, inconsistent and unfamiliar inputs."""
import pytest

from fireline.ingest import IngestError, Log, Record, assess

LIMITS = {"weather": 90, "perimeter": 360}


def at(hhmm):
    return f"2025-03-01T{hhmm}:00+05:30"


def wind(seen, arrived, speed=3.0, quality="measured"):
    return Record("weather", "station", at(seen), at(arrived), 1000.0, quality,
                  {"wind_speed_ms": speed, "wind_from_deg": 90.0, "temp_c": 30.0, "humidity_pct": 30.0})


def burned(seen, arrived, n=20):
    return Record("perimeter", "satellite", at(seen), at(arrived), 375.0, "estimated", {"cells": [[1, k] for k in range(n)]})


@pytest.fixture
def log(tmp_path):
    out = Log(tmp_path / "log.jsonl")
    out.add(wind("11:00", "11:10"))
    out.add(burned("08:00", "11:00"))
    return out


def test_fresh_inputs_pass(log):
    latest, reasons = assess(log, at("11:30"), LIMITS)
    assert not reasons and set(latest) == {"weather", "perimeter"}


def test_what_has_not_arrived_is_not_used(log):
    log.add(wind("11:20", "11:45", speed=9.0))
    assert assess(log, at("11:30"), LIMITS)[0]["weather"].values["wind_speed_ms"] == 3.0
    assert assess(log, at("11:50"), LIMITS)[0]["weather"].values["wind_speed_ms"] == 9.0


def test_stale_and_missing_inputs_are_named(log, tmp_path):
    assert any("weather is" in r for r in assess(log, at("13:00"), LIMITS)[1])
    assert any("perimeter is" in r for r in assess(log, at("15:00"), LIMITS)[1])
    assert len(assess(Log(tmp_path / "empty.jsonl"), at("11:30"), LIMITS)[1]) == 2


def test_a_shrinking_fire_and_unfamiliar_weather_are_refused(log):
    log.add(burned("10:00", "11:20", n=10))
    log.add(wind("11:20", "11:25", speed=25.0))
    reasons = assess(log, at("11:30"), LIMITS, envelope={"wind_speed_ms": (0, 12)})[1]
    assert any("shrank" in r for r in reasons) and any("outside" in r for r in reasons)


@pytest.mark.parametrize("bad", [dict(seen="11:00", arrived="10:00"), dict(seen="11:00", arrived="11:10", speed=float("nan")),
                                 dict(seen="11:00", arrived="11:10", speed=-1.0)])
def test_impossible_records_are_rejected(bad):
    with pytest.raises(IngestError):
        wind(**bad)
    with pytest.raises(IngestError):
        Record("weather", "station", "2025-03-01T11:00:00", at("11:00"), 1.0, "measured", {})


def test_the_log_survives_a_restart_and_finds_tampering(log):
    assert len(Log(log.path).records) == 2
    lines = log.path.read_text().splitlines()
    log.path.write_text("\n".join([lines[0].replace("3.0", "8.0"), lines[1]]) + "\n")
    with pytest.raises(IngestError):
        Log(log.path)
    log.path.write_text(lines[0] + "\n" + lines[1][:40])   # power cut while writing
    with pytest.raises(IngestError):
        Log(log.path)
