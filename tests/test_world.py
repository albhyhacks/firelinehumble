from dataclasses import replace

import numpy as np
import pytest

from conftest import flat
from fireline.engine import simulate
from fireline.policies import nearest, none
from fireline.snapshot import wind_by_step
from fireline.synthetic import make_map
from fireline.units import TRAVELLING
from fireline.world import BURN, World, read_log, replay, write_log

SEEDS = range(40)  # development seeds only


@pytest.fixture(scope="module")
def worlds():
    return [World(make_map(s), s).run(nearest) for s in SEEDS]


def test_no_orders_gives_the_plain_fire():
    for s in range(10):
        snap = make_map(s)
        w = World(snap, s).run(none)
        np.testing.assert_array_equal(
            w.ignition, simulate(snap, wind_by_step(snap, 720), np.full((64, 64), np.inf), s, 720))
        assert np.isinf(w.cut_time).all()


def test_crews_never_enter_fire(worlds):
    cuts = moves = 0
    for w in worlds:
        burned_out = w.ignition + BURN[w.snap.fuel]
        for uid in [u.id for u in w.units]:
            trail = [tuple(m) for e in w.log if e["type"] == "moved" and e["unit"] == uid for m in e["trail"]]
            for (t, r, c), (left, *_) in zip(trail, trail[1:] + [(720.0,)]):
                assert not w.snap.blocked[r, c]
                if w.ignition[r, c] < np.inf:  # it must leave before the fire or come after it
                    assert left <= w.ignition[r, c] or t >= burned_out[r, c]
            moves += len(trail)
        cuts += np.isfinite(w.cut_time).sum()
        assert w.overrun == 0
    assert moves > 500 and cuts > 200


def test_no_cell_is_taken_twice_and_cut_cells_do_not_burn(worlds):
    for w in worlds:
        cells = [tuple(e["cell"]) for e in w.log if e["type"] == "cut"]
        assert len(cells) == len(set(cells)) == sum(u.cells_cut for u in w.units)
        assert np.isinf(w.ignition[np.isfinite(w.cut_time)]).all()


def test_two_crews_never_hold_the_same_target():
    def grab(obs):  # everyone asks for the same cells
        held.append([u.target for u in obs.units if u.target])
        return {u.id: (32, 40 + obs.now // 100) for u in obs.units}
    held = []
    units = [{"id": f"u{k}", "row": 30 + k, "col": 45} for k in range(4)]
    w = World(replace(flat(), units=units), 0).run(grab)
    assert any(held) and all(len(h) == len(set(h)) for h in held)
    assert any(e["type"] == "refused" for e in w.log)


def test_rest_and_capacity_are_respected(worlds):
    rests = 0
    for w in worlds:
        for u in w.units:
            times = [e["minute"] for e in w.log if e["type"] == "cut" and e["unit"] == u.id]
            assert (np.diff(times) >= 10 - 1e-9).all()
            for k in range(8, len(times), 8):
                assert times[k] - times[k - 1] >= 30 + 10 - 1e-9
                rests += 1
    assert rests > 0


def test_replay_matches_exactly(worlds, tmp_path):
    for w in worlds[:15]:
        write_log(w.log, tmp_path / "run.jsonl")
        again = replay(w.snap, read_log(tmp_path / "run.jsonl"))
        np.testing.assert_array_equal(again.ignition, w.ignition)
        np.testing.assert_array_equal(again.cut_time, w.cut_time)
        assert again.log == w.log and again.units == w.units


def test_replay_refuses_the_wrong_map(worlds):
    with pytest.raises(ValueError, match="map"):
        replay(make_map(99), worlds[0].log)


def test_observation_hides_the_future_and_is_read_only():
    def spy(obs):
        assert set(vars(obs)) == {"now", "snap", "ignition", "cut_time", "danger", "units"}
        assert obs.snap.wind_time.max() <= obs.now
        assert (obs.ignition[np.isfinite(obs.ignition)] <= obs.now).all()
        for a in (obs.ignition, obs.cut_time, obs.danger, obs.snap.fuel, obs.snap.wind_uv):
            with pytest.raises(ValueError):
                a[0] = 0
        seen.append(obs)
        return {}
    seen = []
    World(make_map(1), 1).run(spy)
    assert len(seen) == 60


def test_same_view_whatever_the_hidden_future_is():
    # Change the wind after minute 300: everything published before then must be identical.
    snap = make_map(8)
    wind = snap.wind_uv.copy()
    wind[snap.wind_time > 300] *= -1
    views = []
    for s in (snap, replace(snap, wind_uv=wind)):
        seen = []
        World(s, 8).run(lambda obs: seen.append(obs) or nearest(obs))
        views.append([o for o in seen if o.now <= 300])
    for a, b in zip(*views):
        np.testing.assert_array_equal(a.danger, b.danger)
        np.testing.assert_array_equal(a.ignition, b.ignition)
        assert a.units == b.units


def test_bad_orders_are_refused_not_fatal():
    w = World(make_map(1), 1)
    w.step({"nobody": (1, 1), "unit-1": (99, 0), "unit-2": tuple(int(x) for x in w.snap.ignition[0])})
    assert [e["type"] for e in w.log].count("refused") == 3
    assert not any(u.state == TRAVELLING for u in w.units)


def test_contained_means_no_later_ignition(worlds):
    contained = [w for w in worlds if w.contained_at is not None]
    assert contained
    for w in contained:
        assert not ((w.ignition > w.contained_at) & (w.ignition < np.inf)).any()


def test_overrun_counts_a_crew_caught_mid_step_once(monkeypatch):
    snap = make_map(8)
    lit = np.nan_to_num(World(snap, 8).run(none).ignition, posinf=0)
    r, c = (int(x) for x in np.argwhere((lit > 200) & (lit < 600) & (lit % 10 > 1))[0])
    monkeypatch.setattr("fireline.world.advance", lambda unit, *_: (unit, None, []))  # crews freeze
    w = World(snap, 8)
    w.units = [replace(w.units[0], row=r, col=c)]
    w.run(none)
    assert w.overrun == 1
    assert [e["now"] for e in w.log if e["type"] == "overrun"] == [lit[r, c] // 10 * 10]


def test_changed_wind_keeps_the_past_and_replays():
    snap = make_map(8)
    plain, w = World(snap, 8).run(nearest), World(snap, 8)
    while w.now < 300:
        w.step(nearest(w.observe()))
    seen = w.observe().ignition
    w.change_wind(-9.0, 0.0)
    np.testing.assert_array_equal(w.observe().ignition, seen)
    assert w.observe().snap.wind_uv[-1].tolist() == [-9.0, 0.0]
    w.run(nearest)
    assert (w.ignition != plain.ignition).any()
    again = replay(snap, w.log)
    np.testing.assert_array_equal(again.ignition, w.ignition)
    assert again.log == w.log


def test_waiting_crews_walk_there_and_the_run_replays():
    snap = make_map(8)
    w = World(snap, 8)
    open_cells = np.argwhere(~snap.blocked & (np.hypot(*np.ogrid[-60:4, -60:4]) < 8))
    cell = tuple(int(x) for x in open_cells[0])
    w.step({}, {"unit-1": cell})
    w.run(none)
    assert w.units[0].cell == cell and w.units[0].distance_m > 0
    assert replay(snap, w.log).log == w.log
    with pytest.raises(ValueError, match="wait"):
        World(snap, 8).step({}, {"unit-1": (99, 0)})
