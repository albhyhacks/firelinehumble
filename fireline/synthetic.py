"""Made-up maps from a seed: hills, mixed fuels, a wind shift and one ignition point."""
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter

from . import CONFIG
from .snapshot import LAYERS, N, STEP, Snapshot

C = CONFIG["synthetic"]


def make_map(seed, crews=C["units"]):
    """The map and fire depend on the seed only, never on how many crews there are."""
    rng = np.random.default_rng(seed)

    def noise(width):
        """Smooth random field, evenly spread over 0-1."""
        a = gaussian_filter(rng.normal(size=(N, N)), width, mode="nearest")
        return a.ravel().argsort().argsort().reshape(N, N) / (N * N - 1)

    def between(limits, a):
        return limits[0] + (limits[1] - limits[0]) * a

    hills = gaussian_filter(rng.normal(size=(N, N)), C["hill_cells"], mode="nearest")
    elevation = between(C["elevation_m"], (hills - hills.min()) / np.ptp(hills))
    fuel = 1 + np.searchsorted(np.cumsum(C["fuel_share"])[:-1], noise(C["patch_cells"]), side="right")
    blocked = noise(C["patch_cells"]) < C["water_share"]
    moisture = between(C["moisture"], noise(C["patch_cells"])) + C["shola_extra_moisture"] * (fuel == 5)

    # Wind: steady with some wobble, then a shift to a new direction that stays.
    t = np.arange(0, C["wind_hours"] * 60, STEP)
    shift = rng.choice([-1, 1]) * rng.uniform(*C["wind_shift_deg"])
    wind_from = np.radians(rng.uniform(0, 360) + shift * (t >= rng.uniform(*C["wind_shift_min"]))
                           + rng.normal(0, C["wind_jitter_deg"], len(t)))
    speed = rng.uniform(*C["wind_speed"])
    wind_uv = np.stack([-speed * np.sin(wind_from), -speed * np.cos(wind_from)], axis=1)

    # Two roads crossing the map, from their own random numbers so the fire stays the same.
    walk, road = np.random.default_rng([seed, 2]), np.zeros((N, N), bool)
    for across in (False, True):
        line = np.clip(walk.integers(N // 4, 3 * N // 4) + np.cumsum(walk.integers(-1, 2, N)), 0, N - 1)
        road[(np.arange(N), line) if across else (line, np.arange(N))] = True

    middle = np.argwhere((fuel > 0) & ~blocked)
    middle = middle[((middle >= N // 4) & (middle < 3 * N // 4)).all(axis=1)]
    starts = np.concatenate([rng.integers(0, N, (4, 2)),  # always 4 draws here, so the rest of the map is fixed
                             np.random.default_rng([seed, 1]).integers(0, N, (max(crews - 4, 0), 2))])
    units = [{"id": f"unit-{i + 1}", "row": int(r), "col": int(c)} for i, (r, c) in enumerate(starts[:crews])]
    return Snapshot(
        elevation=elevation, fuel=fuel, density=between(C["density"], noise(C["patch_cells"])),
        moisture=moisture, blocked=blocked, value=between(C["value"], noise(C["hill_cells"])),
        wind_time=t, wind_uv=wind_uv, ignition=rng.choice(middle, 1), units=units,
        road_m=distance_transform_edt(~road) * CONFIG["grid"]["cell_m"],
        labels={k: "synthetic" for k in LAYERS})
