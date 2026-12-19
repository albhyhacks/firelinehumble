import time
from dataclasses import replace

import numpy as np
import pytest

from conftest import flat
from fireline.engine import earliest, forecast, simulate
from fireline.snapshot import wind_by_step
from fireline.synthetic import make_map

NEVER = np.full((64, 64), np.inf)
SEEDS = range(40)  # development seeds only


def run(snap, seed=0, t_end=360, cut=NEVER):
    return simulate(snap, wind_by_step(snap, 720), cut, seed, t_end)


def offsets(fires):
    """Row and column distance from the centre of every burned cell, all fires together."""
    cells = np.concatenate([np.argwhere(np.isfinite(f)) for f in fires]) - 32
    return cells[:, 0], cells[:, 1]


def test_west_wind_pushes_fire_east():
    fires = [run(flat(wind=(6.0, 0.0)), s) for s in SEEDS]
    rows, cols = offsets(fires)
    assert cols.mean() > 3
    assert abs(rows.mean()) < 0.5 * cols.mean()
    assert cols.max() > 2 * -cols.min()


def test_south_wind_pushes_fire_north():
    rows, _ = offsets([run(flat(wind=(0.0, 6.0)), s) for s in SEEDS])
    assert rows.mean() < -3


def test_fire_climbs_faster_than_it_descends():
    hill = np.tile(np.arange(64)[::-1, None] * 25.0, (1, 64))  # north is uphill
    fires = [run(flat(elevation=hill), s) for s in SEEDS]
    up = [f[31, 32] for f in fires if np.isfinite(f[31, 32])]
    down = [f[33, 32] for f in fires if np.isfinite(f[33, 32])]
    assert up and down and np.median(up) < np.median(down)
    rows, _ = offsets(fires)
    assert -rows.min() > rows.max()


def test_wetter_fuel_is_slower_and_smaller():
    dry = [run(flat(moisture=0.05), s) for s in SEEDS]
    wet = [run(flat(moisture=0.15), s) for s in SEEDS]
    assert np.mean([np.isfinite(f).sum() for f in wet]) < np.mean([np.isfinite(f).sum() for f in dry])
    ring = np.s_[31:34, 31:34]  # the first neighbours, in fires where both burn
    pairs = [(d[ring], w[ring]) for d, w in zip(dry, wet)]
    both = [(d[k], w[k]) for d, w in pairs for k in [np.isfinite(d) & np.isfinite(w) & (d > 0)]]
    assert np.concatenate([w for _, w in both]).mean() > np.concatenate([d for d, _ in both]).mean()


def test_cell_cut_before_ignition_never_burns():
    for s in range(10):
        snap = make_map(s)
        free = run(snap, s)
        burned = np.isfinite(free) & (free > 0)
        cut = np.where(burned, free - 1e-6, np.inf)
        cut[::2] = np.inf
        assert np.isinf(run(snap, s, cut=cut)[np.isfinite(cut)]).all()


def test_closed_line_holds_the_fire():
    cut = NEVER.copy()
    cut[28:37, 28:37] = 0
    cut[29:36, 29:36] = np.inf
    fires = [run(flat(wind=(8.0, 0.0)), s, 720, cut) for s in SEEDS]
    rows, cols = offsets(fires)
    assert max(abs(rows).max(), abs(cols).max()) <= 3


def test_same_inputs_give_identical_output():
    for s in range(10):
        np.testing.assert_array_equal(run(make_map(s), s), run(make_map(s), s))


def test_longer_run_does_not_change_the_first_six_hours():
    for s in range(20):
        a, b = run(make_map(s), s, 360), run(make_map(s), s, 720)
        np.testing.assert_array_equal(a, np.where(b <= 360, b, np.inf))


def test_cut_changes_nothing_before_it():
    for s in range(20):
        snap = make_map(s)
        free, cut = run(snap, s), NEVER.copy()
        cut[::3] = 120
        held = run(snap, s, cut=cut)
        np.testing.assert_array_equal(free[free <= 120], held[free <= 120])
        np.testing.assert_array_equal(free <= 120, held <= 120)


def test_water_and_non_burnable_cells_never_burn():
    for s in range(20):
        assert np.isinf(run(make_map(s), s)[~make_map(s).burnable]).all()


def test_spread_matches_hand_worked_time():
    # Grass, no wind, flat, r = 0.5: damping = 1 - 1.295 + 1.2775 - 0.44 = 0.5425
    # Stop at 95 min, before any cell can be reached by a second step.
    t = np.concatenate([run(flat(moisture=0.15), s, 95)[32, [31, 33]] for s in SEEDS])
    assert np.isfinite(t).any()
    assert np.allclose(t[np.isfinite(t)], 100 / (2.0 * 0.5425))


def test_spread_chance_matches_formula():
    # First neighbours at the same damping: direct chance is 0.475 * 0.5425. Stop before any second step.
    hits = np.mean([np.isfinite(run(flat(moisture=0.15), s, 95)[32, [31, 33]]) for s in range(4000)])
    assert hits == pytest.approx(0.475 * 0.5425, abs=0.02)


@pytest.mark.parametrize("snaps", [[make_map(s) for s in range(35)], [flat(wind=(20.0, 0.0))] * 35],
                         ids=["maps", "storm"])
def test_speed_gate_3500_fires_under_2_seconds(snaps):
    winds = [wind_by_step(s, 360) for s in snaps]
    run(snaps[0])  # compile first
    start = time.perf_counter()
    for snap, wind in zip(snaps, winds):
        for seed in range(100):
            simulate(snap, wind, NEVER, seed, 360)
    took = time.perf_counter() - start
    print(f"3,500 fires in {took:.2f} s")
    assert took < 2


def test_forecast_with_true_wind_and_seed_continues_the_real_fire():
    for s in range(20):
        snap = make_map(s)
        wind, truth = wind_by_step(snap, 720), run(make_map(s), s, 720)
        observed = np.where(truth <= 120, truth, np.inf)
        np.testing.assert_array_equal(forecast(snap, observed, 120, wind, NEVER, s, 720), truth)


def test_forecast_keeps_the_past_and_ignores_later_times():
    for s in range(20):
        snap = make_map(s)
        wind, truth = wind_by_step(snap, 720), run(make_map(s), s, 720)
        seen = truth <= 120
        a = forecast(snap, np.where(seen, truth, np.inf), 120, wind, NEVER, s + 1, 720)
        b = forecast(snap, truth, 120, wind, NEVER, s + 1, 720)  # handed the future by mistake
        np.testing.assert_array_equal(a, b)
        np.testing.assert_array_equal(a[seen], truth[seen])
        assert (a[~seen] > 120).all()


def test_forecast_treats_overdue_neighbours_as_failed():
    snap = flat()
    observed = NEVER.copy()
    observed[32, 32] = 0
    wind = wind_by_step(snap, 720)
    early = [np.isfinite(forecast(snap, observed, 10, wind, NEVER, s, 720)).sum() for s in SEEDS]
    late = [np.isfinite(forecast(snap, observed, 200, wind, NEVER, s, 720)).sum() for s in SEEDS]
    assert max(early) > 1
    assert max(late) == 1


def test_forecast_respects_cuts_but_not_on_burned_cells():
    snap, cut = make_map(1), np.zeros((64, 64))
    observed = NEVER.copy()
    observed[tuple(snap.ignition[0])] = 0
    out = forecast(snap, observed, 10, wind_by_step(snap, 720), cut, 0, 720)
    np.testing.assert_array_equal(out, observed)


def test_earliest_bounds_the_real_fire_while_the_wind_holds():
    # Over a wind shift this cannot hold: a cell lit later may spread faster in the new wind.
    for s in range(30):
        snap, wind = make_map(s), wind_by_step(make_map(s), 720)
        truth = run(snap, s, 720)
        for now in (60, 120, 240):
            seen = np.where(truth <= now, truth, np.inf)
            early = earliest(snap, seen, now, wind[:now // 10 + 1], NEVER)  # latest wind is held
            this_step = truth <= now + 10
            assert (early[this_step] <= truth[this_step]).all()
        steady = replace(snap, wind_time=np.array([0.0]), wind_uv=snap.wind_uv[:1])
        truth = run(steady, s, 720)
        early = earliest(steady, np.where(truth <= 120, truth, np.inf), 120, steady.wind_uv, NEVER)
        assert (early <= truth).all()
