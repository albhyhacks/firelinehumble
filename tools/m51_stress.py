"""Stress cases for v5.1 against v5, v4 and v3 on SIM2 (PROTOCOL_V51.md, criterion 8). Seeds 6000-6011 per case, run once.

    PYTHONPATH=. python tools/m2_stress.py
"""
import json
import sys
from multiprocessing import Pool

import numpy as np

from tools import m51_eval as E


def main():
    out = E.OUT / "stress.json"
    if out.exists():
        sys.exit("already run: evidence/V51/stress.json is kept")
    seeds = list(range(6000, 6012))
    result = {"simulated": True, "seeds": [6000, 6011], "cases": {}}
    with Pool(8) as pool:
        for case in ("baseline", *E.STRESS):
            rows = pool.map(E.one, [(s, None if case == "baseline" else case) for s in seeds], chunksize=1)
            mean = lambda m, t, key: round(float(np.mean([r[m][t][key] for r in rows])), 3)
            result["cases"][case] = {m: {"affected_iou": mean(m, "affected", "iou"), "burning_iou": mean(m, "burning", "iou"),
                                         "affected_recall": mean(m, "affected", "recall"), "affected_precision": mean(m, "affected", "precision")} for m in E.MODELS}
            result["cases"][case]["v51_affected_iou_not_below_v4"] = bool(result["cases"][case]["v51"]["affected_iou"] >= result["cases"][case]["v4"]["affected_iou"])
            print(case, result["cases"][case], flush=True)
    result["criterion_8_passes"] = all(c["v51_affected_iou_not_below_v4"] for c in result["cases"].values())
    out.write_text(json.dumps(result, indent=1))
    print("criterion 8:", result["criterion_8_passes"])


if __name__ == "__main__":
    main()
