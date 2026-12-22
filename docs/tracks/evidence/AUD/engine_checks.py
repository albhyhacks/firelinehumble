"""Audit of engine.py behaviour. PYTHONPATH=. python docs/tracks/evidence/AUD/engine_checks.py"""
import numpy as np

from fireline.engine import BASE, CELL, CHANCE, PARAMS, _spread

N = 257
MID = N // 2


def grow(fuel, density=0.75, wind=(0.0, 0.0), seed=0, t_end=1e9, certain=False, chance=CHANCE):
    start = np.full((N, N), np.inf)
    start[MID, MID] = 0
    flat = np.zeros((N, N))
    return _spread(start, -1.0, flat, np.full((N, N), fuel), flat + density, flat + 0.06, np.ones((N, N), bool),
                   np.array([wind], float), np.full((N, N), np.inf), seed, t_end, PARAMS, BASE, chance, CELL, 10, certain)


print("1. Share of single-cell fires that stop by themselves before 100 cells (no wind, flat, 6% moisture, 100 seeds)")
for fuel, name in [(1, "grass"), (2, "shrub"), (3, "dry forest"), (4, "plantation"), (5, "shola")]:
    for density in (0.5, 0.75, 1.0):
        size = np.array([np.isfinite(grow(fuel, density, seed=s)).sum() for s in range(100)])
        print(f"  {name:11} density {density:.2f}  chance x density {CHANCE[fuel] * density:.2f}  died {np.mean(size < 100):.2f}")

print("2. Shape of a windless fire on flat ground: radius reached in each direction, spread certain (600 min)")
lit = grow(1, certain=True, t_end=6000)
r, c = np.nonzero(np.isfinite(lit))
for deg in (0, 22.5, 45):
    a = np.radians(deg)
    on = np.abs((r - MID) * np.cos(a) - (c - MID) * np.sin(a)) < 0.75
    print(f"  {deg:5} deg: {CELL * np.hypot(r - MID, c - MID)[on].max():.0f} m")

print("3. Head direction of a wind-driven fire for wind blowing towards a bearing (spread certain)")
for bearing in (90, 67.5, 45, 112.5):
    a = np.radians(bearing)
    lit = grow(1, wind=(6 * np.sin(a), 6 * np.cos(a)), certain=True, t_end=300)
    r, c = np.nonzero(np.isfinite(lit))
    east, north = c - MID, MID - r
    far = np.argmax(np.hypot(east, north))
    print(f"  wind towards {bearing:5}: fire head at {np.degrees(np.arctan2(east[far], north[far])) % 360:.1f} deg")
