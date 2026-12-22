"""Stress cases for v5.2 on SIM2 (PROTOCOL_V52.md, criterion 8). Seeds 8000-8007 per case, run once.

    PYTHONPATH=. python tools/m2_stress.py
"""
import json
import sys
from multiprocessing import Pool

import numpy as np

from tools import m52_eval as E


def main():
    E.COND = "X"
    E.MODELS = ("v3", "v4", "v51", "v52", "union")
    out = E.OUT / "stress.json"
    if out.exists():
        sys.exit("already run: evidence/V52/stress.json is kept")
    seeds = list(range(8000, 8008))
    result = {"simulated": True, "seeds": [8000, 8007], "cases": {}}
    with Pool(8) as pool:
        for case in ("baseline", *E.STRESS):
            rows = pool.map(E.one, [(s, None if case == "baseline" else case) for s in seeds], chunksize=1)
            mean = lambda m, t, key: round(float(np.mean([r[m][t][key] for r in rows])), 3)
            result["cases"][case] = {m: {"affected_iou": mean(m, "affected", "iou"), "burning_iou": mean(m, "burning", "iou"),
                                         "affected_recall": mean(m, "affected", "recall"), "affected_precision": mean(m, "affected", "precision")} for m in E.MODELS}
            result["cases"][case]["v52_affected_iou_not_below_v4"] = bool(result["cases"][case]["v52"]["affected_iou"] >= result["cases"][case]["v4"]["affected_iou"])
            print(case, result["cases"][case], flush=True)
    result["criterion_8_passes"] = all(c["v52_affected_iou_not_below_v4"] for c in result["cases"].values())
    out.write_text(json.dumps(result, indent=1))
    print("criterion 8:", result["criterion_8_passes"])


if __name__ == "__main__":
    main()
