"""The only owner of fire and crew state. Policies get an Observation and send back orders."""
import hashlib
import json
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

from . import CONFIG
from .engine import earliest, simulate
from .snapshot import ARRAYS, N, STEP, Snapshot, wind_by_step
from .units import IDLE, Unit, advance

BURN = np.array([CONFIG["fuels"][k]["burn_min"] for k in sorted(CONFIG["fuels"])], float)
START, END = CONFIG["crews"]["start_min"], CONFIG["run"]["end_min"]
RULE = CONFIG["run"]["contained"]
if RULE not in ("possible", "actual"):
    raise ValueError(f"config run.contained: unknown rule {RULE!r}")


@dataclass(frozen=True)
class Observation:
    """What a commander can see at `now`. It holds no seed, no later wind and no later fire."""
    now: int
    snap: Snapshot          # the map, with wind readings up to now only
    ignition: np.ndarray    # minute each cell ignited, inf if it has not
    cut_time: np.ndarray
    danger: np.ndarray      # earliest minute fire could arrive if the wind holds, see units.py
    units: tuple


def _locked(a):
    a = a.copy()
    a.flags.writeable = False
    return a


def _digest(snap):
    h = hashlib.sha256(json.dumps([snap.units, CONFIG], sort_keys=True).encode())
    for name in ARRAYS:
        h.update(getattr(snap, name).tobytes())
    return h.hexdigest()


class World:
    def __init__(self, snap, seed, hidden_speeds=None):
        """`hidden_speeds` makes fuels burn faster or slower than everyone believes. It is never published."""
        self.snap, self.seed, self.now, self.hidden = snap, seed, START, hidden_speeds
        self.cut_time = np.full((N, N), np.inf)
        self.wind = wind_by_step(snap, END)
        self.log = [{"type": "start", "seed": seed, "digest": _digest(snap)}]
        self.contained_at, self.overrun = None, 0
        self._burn_fire()
        self._look()
        self.units = [self._deploy(u) for u in snap.units]
        self._check_contained()

    def _burn_fire(self):
        self.ignition = simulate(self.snap, self.wind, self.cut_time, self.seed, END,
                                 1.0 if self.hidden is None else self.hidden)
        if self.hidden is not None:
            self.cut_time[self.ignition < self.cut_time] = np.inf  # fire came before the crew was done

    def _look(self):
        """Work out what is visible at `now`, once per step."""
        seen = np.where(self.ignition <= self.now, self.ignition, np.inf)
        danger = earliest(self.snap, seen, self.now, self.wind[:self.now // STEP + 1], self.cut_time)
        lit = seen < np.inf
        danger[lit] = np.where(seen + BURN[self.snap.fuel] <= self.now, np.inf, -np.inf)[lit]
        past = self.snap.wind_time <= self.now
        self.view = Observation(
            self.now, replace(self.snap, wind_time=self.snap.wind_time[past], wind_uv=self.snap.wind_uv[past]),
            _locked(seen), _locked(self.cut_time), _locked(danger), ())

    def _deploy(self, u):
        """Crews start at their given cell, or the closest safe one if that is in water or fire."""
        ok = ~self.snap.blocked & (self.view.danger >= self.now + 2 * STEP)
        far = np.hypot(*np.ogrid[-u["row"]:N - u["row"], -u["col"]:N - u["col"]])
        r, c = np.unravel_index(np.where(ok, far, np.inf).argmin(), ok.shape)
        unit = Unit(u["id"], int(r), int(c))
        self._note("moved", unit=unit.id, trail=[[float(self.now), *unit.cell]])
        return unit

    def _note(self, kind, **what):
        self.log.append({"type": kind, "now": self.now, **what})

    def observe(self):
        return replace(self.view, units=tuple(self.units))

    def _check_contained(self):
        if self.contained_at is None:
            if RULE == "possible":
                danger = self.view.danger if self.hidden is None else earliest(
                    self.snap, self.view.ignition, self.now, self.wind[:self.now // STEP + 1], self.cut_time, self.hidden)
                over = not (np.isfinite(danger) & (self.ignition > self.now)).any()
            else:
                over = not ((self.ignition > self.now) & (self.ignition < np.inf)).any()
            if over:
                self.contained_at = self.now
                self._note("contained")

    def _refusal(self, uid, cell, units):
        if uid not in units:
            return "no such crew"
        if not (len(cell) == 2 and all(isinstance(x, int) and 0 <= x < N for x in cell)):
            return "not a cell on the map"
        if units[uid].rest_left > 0:
            return "crew is resting"
        if not self.snap.burnable[cell] or self.ignition[cell] <= self.now or self.cut_time[cell] < np.inf:
            return "cell is burned, cut or cannot burn"
        if any(u.target == cell for u in units.values() if u.id != uid):
            return "another crew has this cell"

    def _give(self, orders):
        units = {u.id: u for u in self.units}
        for uid, cell in orders.items():
            cell = tuple(cell)
            why = self._refusal(uid, cell, units)
            if why:
                self._note("refused", unit=uid, cell=list(cell), why=why)
            elif units[uid].target != cell:
                units[uid] = replace(units[uid], state=IDLE, target=cell, worked=0.0)
        self.units = list(units.values())

    def change_wind(self, u, v):
        """New wind from now on, held until changed again. Nothing that already happened moves."""
        before = self.snap.wind_time < self.now
        self.snap = replace(self.snap, wind_time=np.append(self.snap.wind_time[before], self.now),
                            wind_uv=np.vstack([self.snap.wind_uv[before], [u, v]]))
        self.wind = wind_by_step(self.snap, END)
        self._note("wind", uv=[float(u), float(v)])
        self._burn_fire()
        self._look()

    def step(self, orders, waits=None):
        """Apply orders and play the next 10 minutes. `waits` sends crews without work to a place."""
        if self.now >= END:
            raise ValueError("the run is over")
        waits = {k: tuple(v) for k, v in (waits or {}).items()}
        for uid, cell in waits.items():
            if uid not in {u.id for u in self.units} or not all(0 <= x < N for x in cell) or self.snap.blocked[cell]:
                raise ValueError(f"{uid} cannot wait at {cell}")
        self._note("orders", orders={k: list(v) for k, v in orders.items()},
                   **({"waits": {k: list(v) for k, v in waits.items()}} if waits else {}))
        self.units = [replace(u, wait=waits.get(u.id, u.wait)) for u in self.units]
        self._give(orders)
        danger = self.view.danger
        stays = []
        for i, unit in enumerate(self.units):
            self.units[i], cut, trail = advance(unit, self.snap, danger, self.now)
            places = [(self.now, *unit.cell), *trail]
            leaves = [p[0] for p in trail] + [self.now + STEP]
            stays += [(unit.id, enter, leave, (r, c)) for (enter, r, c), leave in zip(places, leaves)]
            if trail:
                self._note("moved", unit=unit.id, trail=[list(p) for p in trail])
            if cut:
                cell, minute = cut
                self.cut_time[cell] = minute
                self._note("cut", unit=unit.id, cell=list(cell), minute=float(minute))
        self._burn_fire()
        for uid, enter, leave, cell in stays:  # fire reached a crew that was still there
            if enter <= self.ignition[cell] < leave:
                self.overrun += 1
                self._note("overrun", unit=uid, cell=list(cell), minute=float(self.ignition[cell]))
        self.now += STEP
        self._look()
        # A crew walking to a cell that has just ignited is free again.
        self.units = [replace(u, state=IDLE, target=None, worked=0.0)
                      if u.target and self.ignition[u.target] <= self.now else u for u in self.units]
        self._check_contained()

    def run(self, policy):
        while self.now < END:
            self.step(policy(self.observe()))
        return self


def write_log(log, path):
    Path(path).write_text("".join(json.dumps(e) + "\n" for e in log))


def read_log(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def replay(snap, log):
    """Play a logged run again from its orders."""
    if log[0]["digest"] != _digest(snap):
        raise ValueError("this log was made with a different map or config")
    world = World(snap, log[0]["seed"])
    for event in log:
        if event["type"] == "orders":
            world.step(event["orders"], event.get("waits"))
        elif event["type"] == "wind":
            world.change_wind(*event["uv"])
    return world
