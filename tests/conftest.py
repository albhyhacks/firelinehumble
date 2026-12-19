import numpy as np

from fireline.snapshot import LAYERS, Snapshot


def flat(wind=(0.0, 0.0), fuel=1, moisture=0.05, elevation=None, at=(32, 32)):
    """A uniform map, so a test can change one thing at a time."""
    n = (64, 64)
    return Snapshot(
        elevation=np.zeros(n) if elevation is None else elevation,
        fuel=np.full(n, fuel), density=np.ones(n), moisture=np.full(n, moisture),
        blocked=np.zeros(n, bool), value=np.ones(n),
        wind_time=np.array([0.0]), wind_uv=np.array([wind], float),
        ignition=np.array([at]), units=[{"id": "u1", "row": 1, "col": 1}],
        labels={k: "synthetic" for k in LAYERS})
