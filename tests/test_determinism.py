"""Compiled code matches its source, and a wind change does not wait out a slow replanning tick."""
import asyncio
import time

import pytest

from fireline import ai_region, server
from fireline.engine import BASE, CELL, CHANCE, PARAMS, cross
from fireline.planner import Superseded
from fireline.rollout import tables
from fireline.snapshot import load
from fireline.synthetic import make_map


def test_the_planner_tables_are_not_stale():
    """numba does not see that engine.cross, compiled into rollout.py, changed. If this fails, delete __pycache__."""
    snap = make_map(0, 4)
    wind = snap.wind_uv[0]
    _, odds, minutes, _ = tables(snap, wind)
    moves = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if (a, b) != (0, 0)]
    checked = 0
    for r in range(1, 63, 5):
        for c in range(1, 63, 5):
            for d, (dr, dc) in enumerate(moves):
                if not (snap.burnable[r, c] and snap.burnable[r + dr, c + dc]):
                    continue
                want = cross.py_func(snap.elevation, snap.fuel, snap.density, snap.moisture, r, c, dr, dc,
                                     *wind, PARAMS, BASE, CHANCE, CELL)
                assert abs(odds[r * 64 + c, d] - want[0]) < 1e-12
                assert minutes[r * 64 + c, d] == want[1] or abs(minutes[r * 64 + c, d] - want[1]) < 1e-9
                checked += 1
    assert checked > 500


def test_a_wind_change_during_a_replanning_tick_is_answered_within_3_seconds():
    async def go():
        hub = server.Hub()
        await hub.load(72)
        s = hub.session
        # Stop before the slowest replanning tick of the three maps of the server test, the longest the lock is held.
        while s.right.now < 150:
            s.tick()
        tick = asyncio.create_task(hub.change(s.tick))
        await asyncio.sleep(0.05)
        assert hub.lock.locked()
        began = time.perf_counter()
        await hub.wind(90, 8)
        took = time.perf_counter() - began
        await tick
        return took, s.decision["now"], s.right.now

    took, decided, now = asyncio.run(go())
    print(f"wind change answered in {took:.2f} s")
    assert decided == now and took < 3


def test_a_decision_that_is_given_up_leaves_the_planner_as_it_was():
    s = server.Session(21)
    for _ in range(15):
        s.tick()
    p, obs = s.planner, s.right.observe()
    before = (p.name, p.queues, p.planned_at, p.options, list(p.decisions))
    asked = []
    for after in (0, 1, 5):  # given up at once, or part of the way through
        p.stale = lambda: asked.append(1) or len(asked) > after
        asked.clear()
        with pytest.raises(Superseded):
            p.decide(obs)
        assert (p.name, p.queues, p.planned_at, p.options, p.decisions) == before


def test_the_ooty_risk_is_the_same_to_the_last_bit():
    snap = load(ai_region.ROOT / "data" / "ooty.npz")
    assert len({ai_region.predict(snap, 3.0).tobytes() for _ in range(5)}) == 1
