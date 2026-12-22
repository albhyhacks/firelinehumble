"""Demo server: python -m fireline.server, then open http://127.0.0.1:8000

Another port: python -m fireline.server 8001

One shared session. Commands come in over REST, numbered state updates go out over a WebSocket.
"""
import asyncio
import hashlib
import csv
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

import numpy as np
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import CONFIG, ai, research
from .advice import waiting
from .ai_region import SCORE as OOTY_SCORE
from .experiment import bootstrap
from .planner import P, Planner, Superseded, describe
from .policies import nearest
from .rollout import Forecast
from .snapshot import load, wind_by_step
from .synthetic import make_map
from .world import END, World

ROOT = Path(__file__).parent.parent
DEMO = CONFIG["demo"]
NAMES = {s["seed"]: s["name"] for s in DEMO["scenarios"]}
TOWN = 6  # drawn as town or bare ground: cannot burn, but crews can cross it
MAPS = {}  # imported maps in data/, numbered -1, -2 and so on
for k, path in enumerate(p for p in sorted((ROOT / "data").glob("*.npz")) if "fuel" in np.load(p).files):  # not model inputs
    MAPS[-1 - k], NAMES[-1 - k] = path, f"Imported map: {path.stem.replace('_', ' ')}"


_threads = {}


def side_by_side(work, *items):
    """The planner's `map` on a few threads; more than four was no faster. A wind change waits for a replanning tick, so a tick has to be short."""
    pid = os.getpid()  # a forked process has none of its parent's threads, so it needs its own
    if pid not in _threads:
        _threads[pid] = ThreadPoolExecutor(min(4, os.cpu_count()))
    return _threads[pid].map(work, *items)


def risk(obs):
    """Percent of forecast fires that reach each cell in 6 hours if crews do nothing more."""
    if not np.isfinite(obs.danger).any():
        return []
    f = Forecast(obs, wind_by_step(obs.snap, obs.now + 1), P["horizon_min"], P["danger_min"])
    lit = np.array([f.play(P["forecast_seed"] + k)[0] for k in range(P["fires"])])
    return np.rint(100 * np.where(f.lit < np.inf, 0, (lit < np.inf).mean(axis=0))).astype(int).tolist()


class Session:
    """The same fire fought twice: `nearest` on the left, Fireline on the right."""

    def __init__(self, seed, auto=True):
        self.seed, self.auto, self.playing, self.speed = seed, auto, False, 1.0
        self.warnings = []
        if seed in MAPS:
            self.snap = load(MAPS[seed])
            report = MAPS[seed].with_suffix(".report.json")
            self.warnings = [r["text"] for r in json.loads(report.read_text()) if r["kind"] == "default"] \
                if report.exists() else ["No quality report for this map"]
        else:
            self.snap = make_map(seed, DEMO["crews"])
        self.new_fire = ai.predict(self.snap, self.snap.wind_uv[0])
        self.left, self.right = World(self.snap, abs(seed)), World(self.snap, abs(seed))
        self.planner, self.pending, self.switched, self.decision = Planner(self.new_fire, each=side_by_side), False, False, None
        self.newer_wind = threading.Event()  # set while a wind change is waiting for the lock
        self.planner.stale = self.newer_wind.is_set
        self.trails = {"left": {}, "right": {}}
        self.think()

    def think(self):
        """Make a new decision if one is due. Without auto mode a changed plan waits for approval."""
        obs = self.right.observe()
        if self.pending or not np.isfinite(obs.danger).any() or not self.planner.due(obs):
            return
        try:
            self.switched = self.planner.decide(obs) or self.switched
        except Superseded:
            return  # still due, so the waiting wind change decides
        self.decision = self.planner.explain()
        self.pending = self.decision["switched"] and not self.auto

    def tick(self):
        """Play 10 minutes on both sides, unless the run is over or a plan is waiting."""
        if self.pending or self.right.now >= END:
            self.playing = False
            return
        marks = {"left": len(self.left.log), "right": len(self.right.log)}
        self.left.step(nearest(self.left.observe()))
        obs = self.right.observe()
        live = np.isfinite(obs.danger).any()
        self.right.step(self.planner.orders(obs, self.switched) if live else {}, None if live else self.planner.waits(obs))
        self.switched = False
        self.trails = {side: {e["unit"]: e["trail"] for e in getattr(self, side).log[mark:] if e["type"] == "moved"}
                       for side, mark in marks.items()}
        self.think()
        if self.right.now >= END or self.pending:
            self.playing = False

    def wind(self, from_deg, speed):
        self.newer_wind.clear()
        a = np.radians(from_deg)
        for world in (self.left, self.right):
            world.change_wind(-speed * np.sin(a), -speed * np.cos(a))
        self.new_fire = self.planner.ignition = ai.predict(self.snap, self.right.snap.wind_uv[-1])
        self.planner.posts = None
        if not self.pending:
            self.think()
        else:  # the waiting plan was made for the old wind
            self.pending = False
            self.planner.name, self.planner.queues = self.planner.before
            self.planner.planned_at = None
            self.think()

    def answer(self, action, choice=None):
        if not self.pending:
            raise ValueError("no plan is waiting")
        if action == "reject":
            choice = "present line" if "present line" in self.planner.options else "direct attack"
        if action != "approve":
            if choice not in self.planner.options:
                raise ValueError("that is not one of the scored choices")
            self.planner.choose(choice)
            self.decision = self.planner.explain()
        self.pending, self.switched = False, True

    def side(self, name):
        world = getattr(self, name)
        obs = world.observe()
        seen = np.where(np.isfinite(obs.ignition), np.round(obs.ignition, 1), -1)
        chance = risk(obs)
        worth = np.array(chance) * obs.snap.value.ravel() / obs.snap.value.max() if chance else np.zeros(0)
        return {"vulnerable": np.rint(worth).astype(int).tolist(), "ignition": seen.ravel().tolist(), "cut": np.flatnonzero(np.isfinite(obs.cut_time)).tolist(),
                "risk": chance, "trails": self.trails[name],
                "units": [{"id": u.id, "row": u.row, "col": u.col, "state": u.state, "target": u.target}
                          for u in world.units],
                "burned_ha": int(np.isfinite(obs.ignition).sum()), "contained_at": world.contained_at,
                "cells_cut": int(np.isfinite(obs.cut_time).sum()), "overrun": world.overrun,
                "distance_km": round(sum(u.distance_m for u in world.units) / 1000, 1)}

    def state(self):
        u, v = self.right.observe().snap.wind_uv[-1]
        p = self.planner
        line = sorted({c for q in p.queues or [] for c in q})
        return {"seed": self.seed, "name": NAMES[self.seed], "now": self.right.now, "end": END,
                "playing": self.playing, "speed": self.speed, "auto": self.auto, "pending": self.pending,
                "wind": {"from_deg": round(float(np.degrees(np.arctan2(-u, -v))) % 360), "speed": round(float(np.hypot(u, v)), 1)},
                "decision": self.decision, "line": line, "posted": bool(p.posts),
                "new_fire": np.rint(100 * self.new_fire / max(self.new_fire.max(), 1e-12)).astype(int).ravel().tolist(),
                "options": [{"name": n, "headline": describe(n)[0], "text": describe(n)[1],
                             "forecast_ha": o["forecast_ha"], "held_share": o["held_share"], "cells": o["cells"]}
                            for n, o in getattr(p, "options", {}).items()] if self.pending else [],
                "left": self.side("left"), "right": self.side("right")}

    def map(self):
        s = self.snap
        terrain = None
        warnings = list(self.warnings)
        if self.seed in MAPS:
            src = MAPS[self.seed]
            detail = src.with_suffix(".terrain.json")
            if detail.exists():
                try:
                    scene = json.loads(detail.read_text())
                    if (scene["version"] != 1 or scene["snapshot"] != hashlib.sha256(src.read_bytes()).hexdigest()
                            or scene["mesh"] != 224 or len(scene["elevation"]) != 225**2
                            or scene["width"] != 640 or len(scene["cover"]) != 546136):
                        raise ValueError("Incompatible scene")
                    terrain = scene
                except (ValueError, KeyError, TypeError, OSError):
                    warnings.append("Invalid or outdated terrain. Using simulation grid.")
        return {"terrain": terrain, "seed": self.seed, "size": len(s.fuel), "elevation": np.rint(s.elevation).astype(int).ravel().tolist(),
                "moisture": s.moisture.ravel().tolist(), "density": s.density.ravel().tolist(),
                "fuel": np.where(s.burnable, s.fuel, np.where(s.blocked, 0, TOWN)).ravel().tolist(), "ignition": s.ignition.tolist(),
                "burn_min": [f["burn_min"] for _, f in sorted(CONFIG["fuels"].items())], "labels": s.labels, "warnings": warnings,
                "note": next((x["note"] for x in DEMO["scenarios"] if x["seed"] == self.seed and "note" in x), s.about)}


class Hub:
    """Owns the session, the play loop and the open pages."""

    def __init__(self):
        self.lock, self.seq, self.pages, self.message = asyncio.Lock(), 0, set(), None
        self.session, self.woken = None, asyncio.Event()
        self.advising, self.advice = asyncio.Lock(), {}

    async def change(self, work):
        """Run `work` on the session alone, then tell every page."""
        async with self.lock:
            await asyncio.to_thread(work)
            await self._publish()

    async def _publish(self):
        state = await asyncio.to_thread(self.session.state)
        self.seq += 1
        self.message = json.dumps({"seq": self.seq, **state})
        for page in list(self.pages):
            try:
                await page.send_text(self.message)
            except (RuntimeError, WebSocketDisconnect):
                self.pages.discard(page)

    async def load(self, seed):
        def work():
            auto = self.session.auto if self.session else True
            self.session = Session(seed, auto)
        await self.change(work)

    async def wind(self, from_deg, speed):
        """A plan being made now is for wind that is about to change, so it is told to give up."""
        self.session.newer_wind.set()
        await self.change(lambda: self.session.wind(from_deg, speed))

    async def play(self):
        clock = asyncio.get_running_loop().time
        while True:
            if not self.session.playing:
                self.woken.clear()
                await self.woken.wait()
            started = clock()
            await self.change(lambda: self.session.playing and self.session.tick())
            await asyncio.sleep(max(0.02, DEMO["seconds_per_step"] / self.session.speed - (clock() - started)))


hub = None


@asynccontextmanager
async def lifespan(_):
    global hub
    hub = Hub()
    await hub.load(DEMO["scenarios"][0]["seed"])
    loop = asyncio.create_task(hub.play())
    yield
    loop.cancel()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)  # the docs pages load from a CDN


@app.middleware("http")
async def always_check(request, answer):
    """Without this a browser may go on showing the page of an older version."""
    reply = await answer(request)
    reply.headers["Cache-Control"] = "no-cache"
    return reply


class Scenario(BaseModel):
    seed: int


class Run(BaseModel):
    playing: bool | None = None
    speed: float | None = Field(None, ge=0.25, le=20)
    auto: bool | None = None


class Wind(BaseModel):
    from_deg: float = Field(ge=0, le=360)
    speed: float = Field(ge=0, le=25)


class Answer(BaseModel):
    action: Literal["approve", "reject", "edit"]
    choice: str | None = None


@app.get("/api/scenarios")
def scenarios():
    return [{"seed": s, "name": n} for s, n in NAMES.items()]


@app.get("/api/map")
def get_map():
    return hub.session.map()


@app.get("/api/state")
def get_state():
    return json.loads(hub.message)


@app.post("/api/scenario")
async def set_scenario(s: Scenario):
    if s.seed not in NAMES:
        raise HTTPException(404, "unknown scenario")
    await hub.load(s.seed)
    return {"seq": hub.seq}


@app.post("/api/run")
async def set_run(r: Run):
    def work():
        s = hub.session
        s.speed = r.speed or s.speed
        if r.auto is not None:
            s.auto = r.auto
            if r.auto and s.pending:
                s.answer("approve")
        if r.playing is not None:
            s.playing = r.playing and not s.pending and s.right.now < END
    await hub.change(work)
    hub.woken.set()
    return {"seq": hub.seq}


@app.post("/api/wind")
async def set_wind(w: Wind):
    if hub.session.right.now >= END:
        raise HTTPException(409, "the run is over")
    await hub.wind(w.from_deg, w.speed)
    return {"seq": hub.seq}


@app.post("/api/plan")
async def set_plan(a: Answer):
    try:
        await hub.change(lambda: hub.session.answer(a.action, a.choice))
    except ValueError as e:
        raise HTTPException(409, str(e)) from e
    return {"seq": hub.seq}


@app.get("/api/advice")
async def advice():
    """What waiting would cost at this moment. Takes a few seconds, so the page asks for it apart."""
    async with hub.lock:
        obs = hub.session.right.observe()
        key = hub.session.seed, hub.session.right.now, obs.snap.wind_uv[-1].tolist()
    async with hub.advising:
        if hub.advice.get("key") != key:
            hub.advice = {"key": key, "now": obs.now, "waits": await asyncio.to_thread(waiting, obs)}
        return {k: v for k, v in hub.advice.items() if k != "key"}


def effort(rows):
    """Time, line and walking per fire, nearest against Fireline. Time only where both contained the fire."""
    pairs = {}
    for r in rows:
        if r["policy"] in ("nearest", "planner"):
            pairs.setdefault(r["seed"], {})[r["policy"]] = r
    out = []
    for name, column, scale in (("Containment time, min after the fire began", "contained_min", 1), ("Line cut, km", "cells_cut", 0.1), ("Walked by all crews, km", "distance_km", 1)):
        both = [(float(p["nearest"][column]) * scale, float(p["planner"][column]) * scale) for p in pairs.values() if p["nearest"][column] and p["planner"][column]]
        near, mine = zip(*both)
        out.append({"name": name, "nearest": round(float(np.mean(near)), 2), "planner": round(float(np.mean(mine)), 2),
                    "saved_95_range": bootstrap(np.subtract(near, mine)), "fires": len(both)})
    return out


@app.get("/api/real_fires")
def real_fires():
    """Two real fires against the simulator, as tools/replay_real_fires.py saved them."""
    path = ROOT / "runs" / "real_fires.json"
    return json.loads(path.read_text())["fires"] if path.exists() else []


@app.get("/api/results")
def results():
    """The saved test runs, exactly as the experiment wrote them."""
    out = []
    for name, title in (("gate_6_crews", "6 crews"), ("test_3_crews", "3 crews"),
                        ("test_half_speed", "6 crews, half speed"), ("test_double_speed", "6 crews, double speed")):
        path = ROOT / "runs" / f"{name}.json"
        if not path.exists():
            continue
        summary = json.loads(path.read_text())
        fires = {}
        with open(path.with_suffix(".csv"), newline="") as f:
            rows = [row for row in csv.DictReader(f) if row["died_early"] == "False"]
        for row in rows:
            fires.setdefault(int(row["seed"]), {})[row["policy"]] = float(row["burned_ha"])
        out.append({"title": title, "file": f"runs/{name}.csv", "seeds": summary["seeds"], "commit": summary["commit"],
                    "fires": summary["fires"], "died_early": summary["died_early"], "policies": summary["policies"], "effort": effort(rows),
                    "each": [{"seed": s, **v} for s, v in sorted(fires.items())]})
    return out


@app.get("/api/ignition")
def ignition_score():
    """The saved held-out scores: the general ignition model, and the one the Ooty map uses."""
    score = ai.saved_score()
    return score and {**score, "ooty": json.loads(OOTY_SCORE.read_text())["test"] if OOTY_SCORE.exists() else None}


# ---------- experimental research mode: its own inputs, nothing shared with the session above

class Updates(BaseModel):
    map: str
    records: list[dict] = Field(max_length=500)
    issue_at: str
    horizon_h: Literal[1, 3, 6, 12] = 3


def _research(work, *given):
    try:
        return work(*given)
    except research.ResearchError as e:
        raise HTTPException(400, str(e)) from e


@app.get("/api/research/maps")
def research_maps():
    return research.maps()


@app.get("/api/research/example")
def research_example(map: str, step: int = 0):
    return _research(research.example, map, step)


@app.post("/api/research/forecast")
def research_forecast(u: Updates):
    return _research(research.forecast, u.map, u.records, u.issue_at, u.horizon_h)


@app.get("/api/research/outcome")
def research_outcome(map: str, step: int = 0, horizon_h: int = 3):
    return _research(research.outcome, map, step, horizon_h)


@app.get("/api/research/state-sources")
def research_state_sources():
    return research.state_sources()


@app.get("/api/research/state")
def research_state(source: str, step: int = 42):
    return _research(research.state_compare, source, step)


@app.get("/api/blackout")
def blackout():
    """Data for web/blackout.html, written by tools/blackout_live.py (old forecast, particle filter, CAL01 truth)."""
    path = ROOT / "datasets" / "processed" / "ps1v3" / "blackout_view.json"
    if not path.exists():
        raise HTTPException(404, "Run tools/ps1.py, tools/ps1_spread.py and tools/blackout_live.py first.")
    return FileResponse(path, media_type="application/json")


@app.websocket("/ws")
async def updates(page: WebSocket):
    await page.accept()
    await page.send_text(hub.message)
    hub.pages.add(page)
    try:
        while True:
            await page.receive_text()
    except WebSocketDisconnect:
        hub.pages.discard(page)


app.mount("/", StaticFiles(directory=ROOT / "web", html=True))


if __name__ == "__main__":
    import uvicorn
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Fireline demo: http://127.0.0.1:{port} (give it a few seconds to start, Ctrl+C stops it)", flush=True)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
