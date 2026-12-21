"""Record of what was observed and when it arrived, and the checks a forecast's inputs must pass.

A forecast issued at time t may use only records that had ARRIVED by t: an observation made earlier but delivered later
does not count. The log is append-only, one JSON object a line, each line carrying the hash of the one before it, so a
changed or removed line is found. Nothing here fetches anything and nothing fills a gap with a guess.

Times are ISO-8601 with an offset.
"""
import json
import math
from dataclasses import asdict, dataclass
from datetime import datetime
from hashlib import sha256
from pathlib import Path

KINDS = ("weather", "perimeter")
QUALITY = ("measured", "analysed", "forecast", "estimated")
WEATHER = {"wind_speed_ms": (0, 60), "wind_from_deg": (0, 360), "temp_c": (-40, 60), "humidity_pct": (0, 100)}
EXTRA = {"gust_ms": (0, 100), "days_since_rain": (0, 400), "rain_30d_mm": (0, 5000)}  # checked when given


class IngestError(ValueError):
    pass


def _time(text):
    try:
        t = datetime.fromisoformat(text)
    except (TypeError, ValueError):
        raise IngestError(f"not a time: {text!r}") from None
    if t.tzinfo is None:
        raise IngestError(f"time without an offset: {text}")
    return t


@dataclass(frozen=True)
class Record:
    kind: str
    source: str
    observed_at: str      # when the thing was seen, or the hour a forecast is for
    available_at: str     # when it arrived here
    resolution_m: float
    quality: str
    values: dict          # weather: WEATHER keys. perimeter: {"cells": [[row, col], ...]} of everything burned

    def __post_init__(self):
        if self.kind not in KINDS or self.quality not in QUALITY or not self.source:
            raise IngestError(f"unknown kind or quality, or no source: {self.kind}, {self.quality}, {self.source!r}")
        seen, arrived = _time(self.observed_at), _time(self.available_at)
        if self.quality != "forecast" and arrived < seen:
            raise IngestError("arrived before it was observed")
        if not (math.isfinite(self.resolution_m) and self.resolution_m > 0):
            raise IngestError("resolution must be above 0 m")
        if self.kind == "weather":
            for name, (low, high) in {**WEATHER, **{n: r for n, r in EXTRA.items() if n in self.values}}.items():
                x = self.values.get(name)
                if not isinstance(x, (int, float)) or not low <= x <= high:
                    raise IngestError(f"{name} must be {low} to {high}, got {x!r}")
        elif not self.values.get("cells") or any(len(c) != 2 or min(c) < 0 for c in self.values["cells"]):
            raise IngestError("a perimeter needs its burned cells as [row, col]")


class Log:
    def __init__(self, path):
        self.path = Path(path)
        self.records, self.head = [], ""
        if not self.path.exists():
            return
        for n, line in enumerate(self.path.read_text().splitlines(), 1):
            try:
                entry = json.loads(line)
                if entry["before"] != self.head:
                    raise IngestError("chain broken")
                self.records.append(Record(**entry["record"]))
            except (ValueError, KeyError, TypeError) as e:
                raise IngestError(f"{self.path.name} line {n}: {e}") from e
            self.head = sha256(line.encode()).hexdigest()

    def add(self, record):
        line = json.dumps({"before": self.head, "record": asdict(record)}, sort_keys=True)
        with self.path.open("a") as f:
            f.write(line + "\n")
        self.records.append(record)
        self.head = sha256(line.encode()).hexdigest()

    def as_of(self, issue_at):
        """Records that had arrived by `issue_at`, oldest observation first."""
        t = _time(issue_at)
        return sorted((r for r in self.records if _time(r.available_at) <= t), key=lambda r: _time(r.observed_at))


def assess(log, issue_at, max_age_min, envelope=None):
    """The newest usable inputs and every reason not to forecast from them. An empty list of reasons means go ahead.

    `max_age_min` gives the greatest age of each kind. `envelope` gives (low, high) of values the model was fitted on.
    """
    now, known = _time(issue_at), log.as_of(issue_at)
    latest, reasons = {}, []
    for kind in KINDS:
        found = [r for r in known if r.kind == kind and _time(r.observed_at) <= now]
        if not found:
            reasons.append(f"no {kind} has arrived")
            continue
        latest[kind] = found[-1]
        age = (now - _time(found[-1].observed_at)).total_seconds() / 60
        if age > max_age_min[kind]:
            reasons.append(f"{kind} is {age:.0f} min old, the limit is {max_age_min[kind]}")
    perimeters = [r for r in known if r.kind == "perimeter"]
    for before, after in zip(perimeters, perimeters[1:]):
        old, new = ({tuple(c) for c in r.values["cells"]} for r in (before, after))
        if len(old - new) > 0.05 * len(old):
            reasons.append(f"burned area shrank between {before.observed_at} ({before.source}) and "
                           f"{after.observed_at} ({after.source})")
    for name, (low, high) in (envelope or {}).items():
        x = latest.get("weather") and latest["weather"].values.get(name)
        if x is not None and not low <= x <= high:
            reasons.append(f"{name} {x} is outside what the model was fitted on ({low:g} to {high:g})")
    return latest, reasons
