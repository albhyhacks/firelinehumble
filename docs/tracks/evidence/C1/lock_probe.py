"""C1: where the time of a wind change goes, with the wait for the shared lock measured directly.

Run from the repository root: PYTHONPATH=. python docs/tracks/evidence/C1/lock_probe.py before.json
A real server on a local port, a real HTTP request and a real WebSocket, as the page does it. The server's code is
not edited: its one lock-holding method, Hub.change, is replaced by the same method with timestamps.
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import httpx
import numpy as np
import uvicorn
import websockets

from fireline import server

HERE, PORT, REPEATS = Path(__file__).parent, 8765, 20
log = []


async def timed_change(self, work):
    """Hub.change as it is, with a clock around each part."""
    kind = work.__qualname__.split(".<locals>")[0]
    asked = time.perf_counter()
    async with self.lock:
        got = time.perf_counter()
        await asyncio.to_thread(work)
        worked = time.perf_counter()
        await self._publish()
    log.append({"kind": kind, "asked": asked, "wait": got - asked, "work": worked - got, "publish": time.perf_counter() - worked})

server.Hub.change = timed_change


async def until(socket, test):
    while True:
        state = json.loads(await asyncio.wait_for(socket.recv(), 60))
        if test(state):
            return state


async def measure(http, socket, playing, phase=0.0):
    """20 wind changes at the same minutes as the server test: maps 21, 72 and 8, from minute 150 on."""
    out, rng = [], np.random.default_rng(0)
    while len(out) < REPEATS:
        for seed in (21, 72, 8):
            await http.post("/api/scenario", json={"seed": seed})
            await http.post("/api/run", json={"playing": True, "speed": 4})
            for turn in range(2):
                if len(out) == REPEATS:
                    break
                if not playing:
                    await http.post("/api/run", json={"playing": True, "speed": 4})
                state = await until(socket, lambda s: s["seed"] == seed and s["now"] >= 150 + 40 * turn)
                if not playing:
                    await http.post("/api/run", json={"playing": False})
                    state = (await http.get("/api/state")).json()
                deg = (state["wind"]["from_deg"] + 120) % 360
                await asyncio.sleep(phase * rng.random())  # a person does not press just after an update
                first = len(log)
                began = time.perf_counter()
                await http.post("/api/wind", json={"from_deg": deg, "speed": 8})
                new = await until(socket, lambda s: s["seed"] == seed and abs(s["wind"]["from_deg"] - deg) <= 1)
                total = time.perf_counter() - began
                await asyncio.sleep(0)
                mine = next(r for r in log[first:] if r["kind"] in ("set_wind", "Hub.wind"))
                out.append({"seed": seed, "turn": turn, "now": new["now"], "total": total, **{k: mine[k] for k in ("wait", "work", "publish")}})
            await http.post("/api/run", json={"playing": False})
            if len(out) == REPEATS:
                break
    return out


def spread(rows, key):
    v = np.array([r[key] for r in rows])
    return {"p50": round(float(np.percentile(v, 50)), 3), "p95": round(float(np.percentile(v, 95)), 3), "max": round(float(v.max()), 3)}


async def main(name):
    web = uvicorn.Server(uvicorn.Config(server.app, host="127.0.0.1", port=PORT, log_level="warning"))
    running = asyncio.create_task(web.serve())
    while not web.started:
        await asyncio.sleep(0.05)
    out = {}
    async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{PORT}", timeout=60, trust_env=False) as http, \
            websockets.connect(f"ws://127.0.0.1:{PORT}/ws", max_size=None, proxy=None) as socket:
        for label, playing, phase in (("paused", False, 0.0), ("playing", True, 0.0), ("playing_random_moment", True, 1.5)):
            rows = await measure(http, socket, playing, phase)
            out[label] = {**{k: spread(rows, k) for k in ("total", "wait", "work", "publish")},
                          "over_3_s": sum(r["total"] >= 3 for r in rows), "rows": rows}
            print(label, {k: v for k, v in out[label].items() if k != "rows"}, flush=True)
    ticks = [r for r in log if r["kind"] == "Hub.play"]
    out["play_tick_hold_s"] = spread([{"hold": r["work"] + r["publish"]} for r in ticks], "hold")
    print("tick holds the lock", out["play_tick_hold_s"])
    web.should_exit = True
    await running
    (HERE / name).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
