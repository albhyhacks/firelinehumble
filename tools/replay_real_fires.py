"""Play two real fires with the present settings and compare with the mapped burned area: python tools/replay_real_fires.py

Offline. Writes runs/real_fires.json. The rules are in PLAN.md, 7.2.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from fireline import CONFIG  # noqa: E402
from fireline.engine import simulate  # noqa: E402
from fireline.snapshot import N, load, wind_by_step  # noqa: E402

FIRES = 200


def overlap(a, b):
    return round(float((a & b).sum() / (a | b).sum()), 3)


def circle(snap, cells):
    """The `cells` cells that can burn closest to the start."""
    r, c = np.mgrid[:N, :N]
    far = np.min([np.hypot(r - a, c - b) for a, b in snap.ignition], axis=0)
    far[~snap.burnable] = np.inf
    out = np.zeros(N * N, bool)
    out[np.argsort(far, axis=None, kind="stable")[:cells]] = True
    return out.reshape(N, N)


def replay(path):
    snap = load(path)
    with np.load(path.with_name(f"{path.stem}_mapped.npz")) as z:
        burned, minutes = z["burned"], z["minute"]
    end = int(minutes[-1]) + 1
    fires = np.array([simulate(snap, wind_by_step(snap, end), np.full((N, N), np.inf), s, end) for s in range(FIRES)])
    out = []
    for real, t in zip(burned, minutes):
        lit = fires <= t
        ha, chance = lit.sum(axis=(1, 2)), lit.mean(axis=0)
        low, middle, high = (int(x) for x in np.percentile(ha, [5, 50, 95]))
        mine, ring = overlap(chance >= 0.5, real), overlap(circle(snap, int(real.sum())), real)
        out.append({"minutes": int(t), "real_ha": int(real.sum()), "simulated_ha": middle, "simulated_90_range": [low, high],
                    "overlap": mine, "overlap_of_circle_with_real_area": ring,
                    "real_cells_given_some_chance": round(float((chance[real] > 0).mean()), 3),
                    "right_size": bool(low <= real.sum() <= high), "useful_shape": mine > ring,
                    "chance": np.rint(100 * chance).astype(int).ravel().tolist(), "real": np.flatnonzero(real).tolist()})
    return {"name": path.stem, "about": snap.about, "start": np.ravel_multi_index(snap.ignition.T, (N, N)).tolist(),
            "wind": [round(float(x), 1) for x in np.hypot(*snap.wind_uv.T)[:6]], "maps": out}


if __name__ == "__main__":
    paths = sorted(p for p in (ROOT / "data" / "real_fires").glob("*.npz") if not p.stem.endswith("_mapped"))
    result = {"simulated_fires": FIRES, "fuels": CONFIG["fuels"], "spread": CONFIG["spread"], "fires": [replay(p) for p in paths]}
    (ROOT / "runs" / "real_fires.json").write_text(json.dumps(result))
    for f in result["fires"]:
        for m in f["maps"]:
            print(f["name"], {k: v for k, v in m.items() if k not in ("chance", "real")})
