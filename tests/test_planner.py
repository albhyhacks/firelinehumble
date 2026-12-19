import time
from dataclasses import replace

import numpy as np
import pytest
from scipy.ndimage import label

from conftest import flat
from fireline import CONFIG
from fireline.engine import earliest, forecast
from fireline.planner import DIRECT, Crews, Planner, describe, lines, on_time, turned
from fireline.policies import nearest
from fireline.experiment import hidden_speeds
from fireline.rollout import Forecast, learn_speeds
from fireline.snapshot import wind_by_step
from fireline.synthetic import make_map
from fireline.world import World, replay

BIG = [8, 21, 29, 32, 72, 77]  # development maps whose fires are large
P = CONFIG["planner"]


def view(seed, until=180):
    w = World(make_map(seed, 6), seed)
    while w.now < until:
        w.step(nearest(w.observe()))
    return w.observe()


def winds(obs):
    return wind_by_step(obs.snap, obs.now + 1)


def test_lines_are_4_connected_and_clear_of_the_fire():
    for s in BIG:
        obs = view(s)
        found = lines(obs)
        assert len(found) > 100
        for name, cells in found.items():
            assert np.isinf(obs.ignition[cells[:, 0], cells[:, 1]]).all()
            assert len(np.unique(cells, axis=0)) == len(cells)
    obs = World(flat(), 3).observe()  # no water or old cuts, so each line must be one piece
    for name, cells in lines(obs).items():
        grid = np.zeros((64, 64), bool)
        grid[tuple(cells.T)] = True
        assert label(grid)[1] == 1, name


def test_full_ring_never_leaks():
    for s in BIG:
        obs = view(s)
        for off in P["stand_off"]:
            cut = np.array(obs.cut_time)
            cells = lines(obs)[f"ring {off}"]
            cut[tuple(cells.T)] = obs.now
            worst = earliest(obs.snap, obs.ignition, obs.now, winds(obs), cut)  # every spread succeeds
            reached = np.argwhere(np.isfinite(worst))
            fire = np.argwhere(np.isfinite(obs.ignition))
            gap = np.sqrt(((reached[:, None] - fire[None]) ** 2).sum(-1)).min(axis=1)
            assert gap.max() <= max(off, 1) + 12 and not np.isfinite(worst[tuple(cells.T)]).any()
            if off == 1:
                assert len(reached) == len(fire) or gap.max() < 12  # only holes inside the fire


def test_split_gives_every_cell_to_one_crew():
    obs = view(8)
    crews = Crews(obs, Forecast(obs, winds(obs), 360, 60).cut_min)
    for cells in lines(obs).values():
        share, done = crews.split(cells)
        assert sorted(map(tuple, np.concatenate(share))) == sorted(map(tuple, cells))
        assert all(len(c) == len(d) and (np.diff(d) >= 10).all() for c, d in zip(share, done))
        sizes = [len(c) for c in share if len(c)]
        assert max(sizes) - min(sizes) <= 1


def test_late_lines_are_dropped():
    share, done = [np.array([[5, 5], [5, 6]])], [np.array([20.0, 40.0])]
    fire = np.full((64, 64), np.inf)
    assert on_time(share, done, fire)
    fire[5, 6] = 41
    assert on_time(share, done, fire)
    fire[5, 6] = 39
    assert not on_time(share, done, fire)


def test_rollout_without_crews_is_exactly_the_engine_forecast():
    for s in BIG:
        obs = view(s)
        f = Forecast(obs, winds(obs), 360, 60)
        for seed in range(12):
            lit, _, _ = f.play(seed)
            np.testing.assert_array_equal(
                lit.reshape(64, 64),
                forecast(obs.snap, obs.ignition, obs.now, winds(obs), obs.cut_time, seed, obs.now + 360))


def test_rollout_of_direct_attack_matches_the_real_world():
    """Same fire, steady wind: the fast crew model must agree with World playing `nearest`."""
    real, fast = [], []
    for s in [*BIG, 0, 1, 19, 47, 55, 61]:
        snap = make_map(s, 6)
        snap = replace(snap, wind_time=snap.wind_time[:1], wind_uv=snap.wind_uv[:1])
        w = World(snap, s)
        f = Forecast(w.observe(), winds(w.observe()), 600, 60)
        fast.append(np.isfinite(f.play(s, [[]] * 6)[0]).sum())
        real.append(np.isfinite(w.run(nearest).ignition).sum())
    print(list(zip(real, fast)))
    assert np.corrcoef(real, fast)[0, 1] > 0.95
    assert np.mean(fast) == pytest.approx(np.mean(real), rel=0.15)


def test_forecast_never_shares_randomness_with_a_world():
    assert P["forecast_seed"] > 1_000_000


def test_leak_future_wind_does_not_change_the_decision():
    for s in BIG[:3]:
        snap, seen = make_map(s, 6), []
        for flip in (1, -1):
            wind = snap.wind_uv.copy()
            wind[snap.wind_time > 180] *= flip
            world, planner = World(replace(snap, wind_uv=wind), s), Planner()
            orders = []
            while world.now <= 180:
                orders.append(planner(world.observe()))
                world.step(orders[-1])
            seen.append((orders, planner.decisions))
        assert seen[0] == seen[1]


def test_decision_takes_under_2_seconds():
    Planner()(view(8))  # compile first
    for s in BIG:
        for until in (120, 240, 360):
            obs, planner = view(s, until), Planner()
            start = time.perf_counter()
            planner(obs)
            planner.explain()
            took = time.perf_counter() - start
            print(f"map {s} minute {until}: {took:.2f} s, {planner.decisions[-1]['choices_scored']} choices")
            assert took < 2


def test_replans_on_time_and_when_the_wind_changes():
    snap = make_map(8, 6)
    steady = replace(snap, wind_time=np.array([0.0, 200.0]), wind_uv=np.array([[5.0, 0.0], [0.0, 5.0]]))
    planner, world = Planner(), World(steady, 8)
    while world.now < 300:
        world.step(planner(world.observe()))
    times = [d["now"] for d in planner.decisions]
    assert times[0] == 120 and 200 in times  # 200 is off the 30-minute rhythm of 120, 150, 180, 210
    assert max(np.diff(times)) <= P["replan_min"]


def test_small_gain_does_not_switch(monkeypatch):
    monkeypatch.setitem(P, "switch_gain", 1.0)  # nothing can gain 100%
    planner = Planner()
    World(make_map(8, 6), 8).run(planner)
    assert [d["switched"] for d in planner.decisions].count(True) == 1


def test_planner_run_replays_and_is_repeatable():
    snap = make_map(29, 6)
    a, b = (World(snap, 29).run(Planner()) for _ in range(2))
    assert a.log == b.log == replay(snap, a.log).log
    assert a.overrun == 0


def test_explanation_is_complete_and_consistent():
    planner = Planner()
    planner(view(8))
    plan = (planner.name, planner.queues)
    d = planner.explain()
    assert d["saved_ha"] == pytest.approx(d["no_action_ha"] - d["forecast_ha"])
    assert 0 <= d["held_share"] <= 1 and 0 <= d["held_share_varied_wind"] <= 1
    assert d["choice"] != d["runner_up"] and d["headline"] in ("ATTACK", "FALL BACK")
    assert f"{d['forecast_ha']:.0f} ha" in d["text"] and f"{d['no_action_ha']:.0f} ha" in d["text"]
    assert (planner.name, planner.queues) == plan
    print(d["text"])


def test_turned_wind():
    np.testing.assert_allclose(turned(np.array([0.0, 4.0]), 90, 0.5), [2.0, 0.0], atol=1e-12)


def test_choices_in_plain_words():
    assert describe(DIRECT)[0] == "ATTACK"
    assert describe("line 120 deg, 4 out, 40 wide") == (
        "FALL BACK", "Fall back and cut a line 400 m out, on the south-east side")
    assert describe("ring 1")[0] == "ATTACK" and describe("ring 7")[0] == "FALL BACK"


def test_a_person_can_choose_another_option():
    planner, obs = Planner(), view(8)
    planner(obs)
    other = next(n for n in planner.options if n != planner.name)
    planner.choose(other)
    d = planner.explain()
    assert planner.name == d["choice"] == other and d["chosen_by_person"]
    assert d["forecast_ha"] == planner.options[other]["forecast_ha"]
    planner.orders(obs, True)


def test_crews_wait_near_likely_new_fires_once_contained():
    snap = make_map(72, 6)
    chance = np.zeros((64, 64))
    chance[10:13, 50:53] = chance[50:53, 12:15] = 1
    w, planner = World(snap, 72), Planner(chance)
    plain = World(snap, 72).run(Planner())
    while w.now < 720:
        obs = w.observe()
        live = np.isfinite(obs.danger).any()
        assert live or w.contained_at is not None
        w.step(planner(obs), None if live else planner.waits(obs))
    assert w.contained_at is not None and len(planner.posts) >= 2
    assert (w.ignition == plain.ignition).all() and w.overrun == 0  # waiting changes nothing about the fire
    assert len(set(planner.posts.values())) == len(planner.posts)
    for post in planner.posts.values():
        assert min(np.hypot(post[0] - r, post[1] - c) for r, c in ((11, 51), (51, 13))) < 12 and not snap.blocked[post]


def test_learning_finds_hidden_fuel_speeds():
    errors = []
    for s in BIG:
        speeds = hidden_speeds(s)
        w = World(make_map(s, 6), s, speeds)
        while w.now < 360:
            w.step({})
        obs = w.observe()
        found = learn_speeds(obs, winds(obs))
        told = found != 1
        errors += list(np.abs(np.log(found[told] / speeds[told])))
    print(np.round(np.exp(errors), 3))
    assert len(errors) >= 10 and np.median(errors) < 0.03


def test_learning_leaves_a_normal_world_alone():
    for s in BIG[:3]:
        obs = view(s, 300)
        np.testing.assert_allclose(learn_speeds(obs, winds(obs)), 1, atol=0.03)


def test_believed_speeds_change_nothing_and_hidden_ones_stay_hidden():
    snap = make_map(29, 6)
    a, b = World(snap, 29).run(nearest), World(snap, 29, np.ones(6)).run(nearest)
    np.testing.assert_array_equal(a.ignition, b.ignition)
    assert a.contained_at == b.contained_at
    assert "hidden" not in vars(World(snap, 29, hidden_speeds(29)).observe())
