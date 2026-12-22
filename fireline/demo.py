"""Play the demo fire as the screen does and save what happens, with and without a live wind change.

python -m fireline.demo      writes runs/demo_fire_v2.json

runs/demo_fire.json is the first saved run (43 ha). It is kept as it was: it does not reproduce (runs/demo_fire_versions.md).

The demo fire was chosen to show the difference, so this is not evidence that Fireline works.
The evidence is the test on unseen fires in runs/gate_6_crews.json.
"""
import json
from itertools import product
from multiprocessing import Pool
from statistics import median

from .server import DEMO, ROOT, Session
from .world import END

SEED, OUT = DEMO["scenarios"][0]["seed"], ROOT / "runs" / "demo_fire_v2.json"
CHANGES = list(product((180, 240, 300, 360), range(0, 360, 45), (4, 8)))  # minute, wind from, m/s


def play(change=None, seed=SEED):
    """Both sides to the end. `change` is (minute, wind from, speed), as if someone moved the sliders."""
    s, calls, burned = Session(seed), [], []
    while True:
        if change and s.right.now == change[0]:
            s.wind(*change[1:])
        if not calls or calls[-1]["call"] != s.decision["headline"]:
            calls.append({"minute": s.decision["now"], "call": s.decision["headline"], "reason": s.decision["text"]})
        if s.right.now % 60 == 0:
            burned.append([s.right.now, s.side("left")["burned_ha"], s.side("right")["burned_ha"]])
        if s.right.now >= END:
            break
        s.tick()
    return {"nearest_ha": burned[-1][1], "fireline_ha": burned[-1][2], "nearest_contained_at": s.left.contained_at,
            "fireline_contained_at": s.right.contained_at, "crews_caught": [s.left.overrun, s.right.overrun],
            "calls": calls, "minute_nearest_fireline_ha": burned}


def main():
    with Pool(8) as pool:
        own, *live = pool.map(play, [None, *CHANGES], chunksize=1)
    saved = [r["nearest_ha"] - r["fireline_ha"] for r in live]
    result = {"seed": SEED, "crews": DEMO["crews"],
              "chosen": "Picked by hand from the development fires to show the difference. Not evidence.",
              "own_wind": own,
              "live_wind_changes": {
                  "tried": len(live), "fireline_burned_less": sum(x > 0 for x in saved), "same": saved.count(0),
                  "fireline_burned_more": sum(x < 0 for x in saved), "median_saved_ha": median(saved),
                  "least_saved_ha": min(saved), "most_saved_ha": max(saved),
                  "crews_caught": [sum(r["crews_caught"][k] for r in live) for k in (0, 1)],
                  "each_minute_from_speed_nearest_fireline": [[*c, r["nearest_ha"], r["fireline_ha"]] for c, r in zip(CHANGES, live)]}}
    OUT.write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result["live_wind_changes"].items() if not k.startswith("each")}, indent=1))
    print(own["calls"], own["minute_nearest_fireline_ha"], sep="\n")


if __name__ == "__main__":
    main()
