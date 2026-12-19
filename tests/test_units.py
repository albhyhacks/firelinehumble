import numpy as np

from conftest import flat
from fireline.units import IDLE, RESTING, Unit, advance, cut_minutes, route

SAFE = np.full((64, 64), np.inf)


def work(unit, snap, danger=SAFE, steps=1, now=0):
    cuts = []
    for k in range(steps):
        unit, cut, trail = advance(unit, snap, danger, now + 10 * k)
        cuts += [cut] if cut else []
    return unit, cuts


def test_travel_speed_on_flat_ground():
    arrive, _ = route(flat(), SAFE, (10, 10), 0)
    assert arrive[10, 20] == 1000 / 40
    assert np.isclose(arrive[13, 13], 3 * 2**0.5 * 100 / 40)


def test_steep_ground_is_slower_to_cross_and_to_cut():
    hill = flat(elevation=np.tile(np.arange(64) * 50.0, (64, 1)))
    assert route(hill, SAFE, (10, 10), 0)[0][10, 20] == 2 * 1000 / 40
    assert cut_minutes(hill, (10, 10)) == 2 * cut_minutes(flat(), (10, 10)) == 20


def test_route_goes_around_water_and_fire():
    from dataclasses import replace
    wall = np.zeros((64, 64), bool)
    wall[:60, 15] = True
    dry = route(flat(), SAFE, (10, 10), 0)[0][10, 20]
    assert route(replace(flat(), blocked=wall), SAFE, (10, 10), 0)[0][10, 20] > 2 * dry
    burning = np.where(wall, -np.inf, np.inf)
    arrive, _ = route(flat(), burning, (10, 10), 0)
    assert arrive[10, 20] > 2 * dry and np.isinf(arrive[10, 15])


def test_route_avoids_cells_about_to_burn():
    danger = SAFE.copy()
    danger[:, 12] = 14  # crew would get there at 5 min and wants 10 spare
    assert np.isinf(route(flat(), danger, (10, 10), 0)[0][10, 20])
    danger[:, 12] = 16
    assert np.isfinite(route(flat(), danger, (10, 10), 0)[0][10, 12])


def test_travel_then_cut_takes_the_right_time():
    unit, cuts = work(Unit("a", 10, 10, target=(10, 14)), flat(), steps=2)
    assert cuts == [((10, 14), 20.0)]  # 4 cells at 2.5 min, then 10 min of cutting
    assert (unit.row, unit.col, unit.state, unit.cells_cut, unit.distance_m) == (10, 14, IDLE, 1, 400)


def test_part_hops_carry_over_between_steps():
    _, cuts = work(Unit("a", 10, 10, target=(10, 17)), flat(), steps=3)
    assert cuts == [((10, 17), 27.5)]


def test_rest_after_eight_cells():
    unit = Unit("a", 10, 10, since_rest=7, target=(10, 10))
    unit, cuts = work(unit, flat())
    assert len(cuts) == 1 and unit.state == RESTING
    unit, _ = work(unit, flat(), steps=2, now=10)
    assert unit.state == RESTING
    unit, _ = work(unit, flat(), now=30)
    assert unit.state == IDLE and unit.since_rest == 0


def test_never_starts_a_cut_it_cannot_finish():
    danger = SAFE.copy()
    danger[10, 10] = 19
    unit, cuts = work(Unit("a", 10, 10, target=(10, 10)), flat(), danger)
    assert not cuts and unit.target is None
    danger[10, 10] = 20
    assert work(Unit("a", 10, 10, target=(10, 10)), flat(), danger)[1]


def test_idle_crew_moves_out_of_danger():
    danger = SAFE.copy()
    danger[5:16, 5:16] = 12
    unit, _ = work(Unit("a", 10, 14), flat(), danger)
    assert np.isinf(danger[unit.row, unit.col])
