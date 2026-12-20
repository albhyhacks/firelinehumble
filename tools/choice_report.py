"""What choosing between attack and fall back is worth: python tools/choice_report.py runs/x.csv [more.csv]"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
from fireline.experiment import bootstrap  # noqa: E402

for path in sys.argv[1:]:
    d = pd.read_csv(path)
    d = d[~d["died_early"]]
    ha = d.pivot(index="seed", columns="policy", values="burned_ha")
    mean = ha.mean().round(2)
    print(f"\n{path}: {len(ha)} fires, mean ha {mean.to_dict()}, crews caught {d.groupby('policy')['overrun'].sum().to_dict()}")
    fixed = ["always_attack", "always_fall_back"]
    for other in fixed:
        gain = (ha[other] - ha["planner"]).to_numpy()
        low, high = bootstrap(gain)
        better = "  <- the better of the two" if other == mean[fixed].idxmin() else ""
        print(f"  Fireline against {other}: saves {gain.mean():.2f} ha ({low:.2f} to {high:.2f}); "
              f"{(gain > 0).sum()} wins, {(gain < 0).sum()} losses, {(gain == 0).sum()} ties{better}")
