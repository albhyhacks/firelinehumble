"""One map format for every source: arrays in `name.npz`, the rest in `name.json`."""
import json
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import CONFIG

N = CONFIG["grid"]["size"]
STEP = CONFIG["grid"]["step_min"]
SOURCES = ("organiser", "observed", "modelled", "synthetic")
# Physical unit of each layer. Files must declare the same ones.
LAYERS = {"elevation": "m", "fuel": "class", "density": "fraction", "moisture": "fraction",
          "blocked": "bool", "value": "score", "road_m": "m", "wind_time": "min", "wind_uv": "m/s",
          "ignition": "cell", "units": "cell"}
WEATHER = {"temp_c": (-40, 60), "humidity": (0, 100), "dry_days": (0, 400), "height_m": (-500, 9000)}
ARRAYS = [k for k in LAYERS if k != "units"]


class SnapshotError(ValueError):
    pass


def _need(ok, message):
    if not ok:
        raise SnapshotError(message)


@dataclass(frozen=True)
class Snapshot:
    elevation: np.ndarray
    fuel: np.ndarray
    density: np.ndarray
    moisture: np.ndarray
    blocked: np.ndarray    # True for water and anything else that cannot burn
    value: np.ndarray
    wind_time: np.ndarray  # minutes; each reading holds until the next
    wind_uv: np.ndarray    # [time, (towards east, towards north)]
    ignition: np.ndarray   # [k, (row, col)], burning at minute 0
    units: list            # dicts with at least id, row, col
    labels: dict           # layer -> one of SOURCES
    road_m: np.ndarray = None  # distance to the nearest road
    weather: dict = None   # afternoon temp_c, humidity (%), dry_days before, and the height_m these hold for
    about: str = ""        # shown with the map: what it is and who to credit

    def __post_init__(self):
        if self.road_m is None:
            object.__setattr__(self, "road_m", np.full((N, N), CONFIG["importer"]["defaults"]["road_m"]))
        for name in ARRAYS:
            a = np.asarray(getattr(self, name))
            _need(a.dtype.kind in "biuf", f"{name}: must be numeric, got {a.dtype}")
            _need(np.isfinite(a).all(), f"{name}: every value must be finite")
            if name in ("fuel", "ignition", "blocked"):
                _need((a == a.astype(int)).all(), f"{name}: must hold whole numbers")
                a = a.astype(np.int64)
            else:
                a = a.astype(np.float64)
            a.flags.writeable = False  # astype copied it, so the caller's array is untouched
            object.__setattr__(self, name, a)
        for name in ("elevation", "fuel", "density", "moisture", "blocked", "value", "road_m"):
            shape = getattr(self, name).shape
            _need(shape == (N, N), f"{name}: shape must be ({N}, {N}), got {shape}")
        for name in ("elevation", "density", "moisture", "value", "road_m"):
            a, (lo, hi) = getattr(self, name), CONFIG["limits"][name]
            _need(lo <= a.min() and a.max() <= hi,
                  f"{name}: range must be {lo} to {hi} {LAYERS[name]}, got {a.min():g} to {a.max():g}")
        _need(np.isin(self.fuel, list(CONFIG["fuels"])).all(), "fuel: unknown class number")
        _need(np.isin(self.blocked, (0, 1)).all(), "blocked: must be 0 or 1")
        blocked = self.blocked.astype(bool)
        blocked.flags.writeable = False
        object.__setattr__(self, "blocked", blocked)

        t, w = self.wind_time, self.wind_uv
        _need(t.ndim == 1 and len(t) and t[0] == 0, "wind_time: must start at minute 0")
        _need((np.diff(t) > 0).all(), "wind_time: must be increasing")
        _need(w.shape == (len(t), 2), f"wind_uv: shape must be ({len(t)}, 2), got {w.shape}")
        _need(np.hypot(*w.T).max() <= CONFIG["limits"]["wind_speed_max"], "wind_uv: wind speed is too high, use m/s")

        g = self.ignition
        _need(g.ndim == 2 and g.shape[1] == 2 and len(g), "ignition: need at least one (row, col)")
        _need(((0 <= g) & (g < N)).all(), "ignition: point is outside the map")
        _need(self.burnable[g[:, 0], g[:, 1]].all(), "ignition: point is on a cell that cannot burn")
        for u in self.units:
            _need({"id", "row", "col"} <= set(u), "units: each needs id, row and col")
            _need(all(isinstance(u[k], int) and 0 <= u[k] < N for k in ("row", "col")),
                  f"units: {u['id']} must be on a whole cell inside the map")
        _need(len({u["id"] for u in self.units}) == len(self.units), "units: ids must be unique")
        if self.weather is not None:
            _need(set(self.weather) == set(WEATHER), f"weather: needs exactly {', '.join(WEATHER)}")
            for name, (lo, hi) in WEATHER.items():
                x = self.weather[name]
                _need(isinstance(x, (int, float)) and lo <= x <= hi, f"weather: {name} must be {lo} to {hi}, got {x}")
        for name in LAYERS:
            _need(self.labels.get(name) in SOURCES, f"{name}: label must be one of {SOURCES}")

    @property
    def burnable(self):
        return (self.fuel > 0) & ~self.blocked


def save(snap, path):
    path = Path(path)
    np.savez_compressed(path, **{k: getattr(snap, k) for k in ARRAYS})
    meta = {"measures": LAYERS, "units": snap.units, "labels": snap.labels, "weather": snap.weather, "about": snap.about}
    path.with_suffix(".json").write_text(json.dumps(meta, indent=1))


def load(path):
    path = Path(path)
    try:
        meta = json.loads(path.with_suffix(".json").read_text())
        with np.load(path, allow_pickle=False) as z:
            arrays = {k: z[k] for k in ARRAYS}
        measures, units, labels = meta["measures"], meta["units"], meta["labels"]
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as e:
        raise SnapshotError(f"cannot read {path.name}: {e}") from e
    for name, unit in LAYERS.items():
        _need(measures.get(name) == unit, f"{name}: must be in {unit}, file says {measures.get(name)}")
    return Snapshot(**arrays, units=units, labels=labels, weather=meta.get("weather"), about=meta.get("about", ""))


def wind_by_step(snap, t_end):
    """The snapshot's own wind at the start of each decision step, [step, (u, v)]."""
    starts = np.arange(0, t_end, STEP)
    return snap.wind_uv[np.searchsorted(snap.wind_time, starts, side="right") - 1]
