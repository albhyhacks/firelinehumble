"""Stress cases for the frozen v4 estimator and front velocity (PROTOCOL_STATE.md addendum). Simulated, run once."""
import heapq
import json

import numpy as np
from scipy.ndimage import uniform_filter

from tools import ps1
from tools import synthetic_fires as S
from tools.state_eval import OUT, one

N, FIRES = 64, 12


def custom(seed, rough=0.5, river=False, spot=False, reverse=False):
    r = np.random.default_rng(seed)
    fuel = uniform_filter(r.normal(0, 1, (N, N)), 5)
    fuel = np.exp(rough * fuel / fuel.std())
    burnable = np.ones((N, N), bool)
    y0, x0 = r.integers(24, 40, 2)
    if river:                                                           # a strip across the path, with one gap
        line, gap = int(x0) + 6, int(r.integers(4, 56))
        burnable[:, line:line + 2] = False
        burnable[gap:gap + 5, line:line + 2] = True
    base, push, wind = r.uniform(0.25, 0.5), r.uniform(0.5, 1.1), 0.0 if river else r.uniform(0, 2 * np.pi)
    burnable[y0, x0] = True
    queue = [(0.0, int(y0), int(x0))]
    if spot:
        y1, x1 = int(np.clip(y0 + 17 * np.sin(wind), 1, N - 2)), int(np.clip(x0 + 17 * np.cos(wind), 1, N - 2))
        burnable[y1, x1] = True
        queue.append((float(r.integers(12, 30)), y1, x1))
    arrival = np.full((N, N), np.inf)
    heapq.heapify(queue)
    while queue:
        at, y, x = heapq.heappop(queue)
        if at >= arrival[y, x] or at > S.STEPS + 8:
            continue
        arrival[y, x] = at
        now = wind + np.pi if reverse and at >= 34 else wind
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                v, w = y + dy, x + dx
                if (dy or dx) and 0 <= v < N and 0 <= w < N and burnable[v, w] and not np.isfinite(arrival[v, w]):
                    speed = base * fuel[v, w] * np.exp(push * (np.cos(np.arctan2(dy, dx) - now) - 0.4))
                    heapq.heappush(queue, (at + np.hypot(dy, dx) / max(speed, 0.02), v, w))
    out = arrival + r.uniform(5, 14, (N, N))
    return {"seed": seed, "arrival": arrival, "out": out, "burnable": burnable, "ignition": int(y0 * N + x0),
            **S.sensors(r, arrival, out), "spot": spot}


def thin(fire, keep):
    return {**fire, "readings": fire["readings"][keep(fire["readings"])]}


CASES = {
    "typical": lambda s: custom(s),
    "irregular fuel": lambda s: custom(s, rough=1.6),
    "barrier": lambda s: custom(s, river=True),
    "spot fire": lambda s: custom(s, spot=True),
    "wind reversal": lambda s: custom(s, reverse=True),
    "one sensor only": lambda s: thin(custom(s), lambda t: t["source_id"] == "S0"),
    "silent 12 steps": lambda s: thin(custom(s), lambda t: ~t["event_step"].between(31, 42)),
}


def main():
    if (OUT / "robust.json").exists():
        raise SystemExit("already run: evidence/STATE/robust.json is kept")
    model, result = ps1.distance_model(), {"simulated": True, "fires_per_case": FIRES, "cases": {}}
    for name, make in CASES.items():
        rows = [one(make(4000 + i), model) for i in range(FIRES)]
        mean = lambda *keys: round(float(np.mean([r[keys[0]][keys[1]][keys[2]] for r in rows])), 3)
        result["cases"][name] = {f"{v}_{t}_iou": mean(v, t, "iou") for v in ("v3", "v4") for t in ("burning", "affected")}
        result["cases"][name].update(distance60_skill=mean("v4", "distance60", "skill"), front60_skill=mean("v4", "carry60", "skill"),
                                     v4_affected_precision=mean("v4", "affected", "precision"))
        print(name, result["cases"][name], flush=True)
    (OUT / "robust.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
